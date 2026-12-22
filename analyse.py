# %% Compréhension métier et exploration
# Mesurer le panier, cibler les offres et repérer les clients sans nouvel achat.
import os
os.environ["OMP_NUM_THREADS"]="1"
os.environ["OPENBLAS_NUM_THREADS"]="1"
import numpy as np, pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split, GridSearchCV, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import (silhouette_score, accuracy_score, precision_score, recall_score,
                             f1_score, roc_auc_score, confusion_matrix, make_scorer)
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.neighbors import KNeighborsClassifier
from sklearn.dummy import DummyClassifier
from sklearn.pipeline import make_pipeline
from collections import Counter, defaultdict
from itertools import combinations
d=pd.read_csv("online_retail.zip",dtype={"InvoiceNo":str,"StockCode":str},parse_dates=["InvoiceDate"])
print(d.shape,d.InvoiceDate.min(),d.InvoiceDate.max())
print(pd.concat([d.isna().sum(),d.nunique()],axis=1,keys=["Absents","Distincts"]))
print(d[["Quantity","UnitPrice"]].describe())
# %% Préparation et ventes brutes
# Les retraits sont successifs, donc sans double compte.
print("Doublons",d.duplicated().sum())
d=d.drop_duplicates()
for motif,mask in [
 ("Avoir",lambda x:x.InvoiceNo.str.startswith("C")),
 ("Quantité",lambda x:x.Quantity<=0),
 ("Prix",lambda x:x.UnitPrice<=0),
 ("Hors catalogue",lambda x:~x.StockCode.str.match("[0-9]"))]:
    m=mask(d)
    print(motif,m.sum())
    d=d.loc[~m].copy()
d["Montant"]=d.Quantity*d.UnitPrice
d.CustomerID=d.CustomerID.astype("Int64")
d.to_csv("ventes.csv.gz",index=False)
tot=d.groupby("InvoiceNo").Montant.sum()
print(len(d),d.CustomerID.isna().sum(),tot.sum(),tot.describe(percentiles=[.25,.5,.75,.95,.99]))
for key,file in [(d.InvoiceDate.dt.strftime("%Y-%m"),"mois"),("Country","pays")]:
    s=d.groupby(key).Montant.sum().round(2)
    if file=="pays":s=s.sort_values(ascending=False)
    print(s.head(13))
    s.to_csv(file+".csv")
# %% Cohorte, cible et partition
ref=pd.Timestamp("2011-09-01")
hist=d[d.InvoiceDate<ref]
a=hist.dropna(subset=["CustomerID"])
f=a.groupby("CustomerID").agg(R=("InvoiceDate",lambda s:(ref-s.max().normalize()).days),
 F=("InvoiceNo","nunique"),M=("Montant","sum"),Produits=("StockCode","nunique"))
f["Panier"]=f.M/f.F
y=pd.Series(f.index.isin(d.loc[d.InvoiceDate>=ref,"CustomerID"]).astype(int),index=f.index,name="Retour")
tr,te=train_test_split(f.index,test_size=.30,stratify=y,random_state=42)
assert a.InvoiceDate.max()<ref and not set(tr)&set(te)
print(y.value_counts(),len(tr),len(te))
# %% Segmentation RFM
z=np.log1p(f[["R","F","M"]])
sc=StandardScaler().fit(z.loc[tr])
Z=sc.transform(z.loc[tr])
models={}
diag=[]
for k in range(2,9):
    km=KMeans(n_clusters=k,n_init=20,random_state=42).fit(Z)
    models[k]=km
    diag.append([k,km.inertia_,silhouette_score(Z,km.labels_)])
diag=pd.DataFrame(diag,columns=["k","Inertie","Silhouette"])
print(diag.round(4))
diag.to_csv("coude.csv",index=False)
seg=pd.Series(models[4].predict(sc.transform(z)),index=f.index,name="Segment")
print(f.groupby(seg).agg({"R":["size","mean"],"F":"mean","M":["mean","median"]}))
# %% Apriori limité aux paires, présence par facture
# Un article rare ne peut appartenir à une paire fréquente.
names=hist.drop_duplicates("StockCode",keep="last").set_index("StockCode").Description.to_dict()
def apriori(t,seuil,conf):
    baskets=t.groupby("InvoiceNo").StockCode.agg(set)
    n=len(baskets)
    cnt=Counter(x for b in baskets for x in b)
    keep={x for x in cnt if cnt[x]>=n*seuil}
    pairs=Counter(p for b in baskets for p in combinations(sorted(b&keep),2))
    rows=[]
    for (x,w),v in pairs.items():
        if v<n*seuil:continue
        for i,j in [(x,w),(w,x)]:
            c=v/cnt[i]
            lift=c*n/cnt[j]
            if c>=conf and lift>1:rows.append([i,j,names[i],names[j],n,v,v/n,c,lift])
    return pd.DataFrame(rows,columns=["X","Y","Article","Suite","N","Paires","Support","Confiance","Lift"]).sort_values(["Lift","Confiance","X"],ascending=[False,False,True])
fr=hist[hist.Country=="France"]
pd.crosstab(fr.InvoiceNo,fr.StockCode).gt(0).to_csv("paniers_FR.csv.gz")
rules={"France":apriori(fr,.03,.60)}
for i,t in a.groupby(a.CustomerID.map(seg)):
    rules[str(i)]=apriori(t,.01,.50)
for key,r in rules.items():
    r.to_csv("regles_"+key+".csv",index=False)
    print(key,len(r))
    print(r.head(10 if key=="France" else 1).round(3).to_string(index=False))
# %% Prédiction du retour et élagage
X=f.join(pd.get_dummies(seg,prefix="S",dtype=int))
cv=StratifiedKFold(5,shuffle=True,random_state=42)
def tune(est,grid):
    g=GridSearchCV(est,grid,cv=cv,scoring=make_scorer(f1_score,pos_label=0))
    g.fit(X.loc[tr],y.loc[tr])
    print(g.best_params_,round(g.best_score_,4))
    return g.best_estimator_
tree=tune(DecisionTreeClassifier(random_state=42,class_weight="balanced",min_samples_leaf=30),
          {"max_depth":[3,4,5],"ccp_alpha":[0,.001,.003,.006]})
print(export_text(tree,feature_names=list(X)))
knn=tune(make_pipeline(StandardScaler(),KNeighborsClassifier()),
         {"kneighborsclassifier__n_neighbors":range(3,32,2),"kneighborsclassifier__weights":["uniform","distance"]})
# %% Évaluation indépendante, classe positive pour les métriques = non-retour
def scores(t,p,r):
    return [accuracy_score(t,p),precision_score(t,p,pos_label=0,zero_division=0),
            recall_score(t,p,pos_label=0),f1_score(t,p,pos_label=0),roc_auc_score(t==0,r),
            *confusion_matrix(t,p,labels=[0,1]).ravel()]
cols=["Exactitude","Precision0","Rappel0","F10","AUC","00","01","10","11"]
metrics={}
out=f.join(seg).join(y)
out["Lot"]=np.where(out.index.isin(te),"test","train")
for label,model in [("Majorité",DummyClassifier(strategy="most_frequent").fit(X.loc[tr],y.loc[tr])),("Arbre",tree),("KNN",knn)]:
    p=model.predict(X.loc[te])
    risk=model.predict_proba(X.loc[te])[:,0]
    metrics[label]=scores(y.loc[te],p,risk)
    out.loc[te,label]=p
    out.loc[te,"Score_"+label]=risk
metrics=pd.DataFrame.from_dict(metrics,orient="index",columns=cols)
print(metrics.round(4).to_string())
metrics.to_csv("scores.csv")
out.to_csv("clients.csv")
for lot,ids in [("train",tr),("test",te)]:
    with open(lot+".tab","w") as file:
        print(*X.columns,"Retour",sep="\t",file=file)
        print(*(["continuous"]*X.shape[1]),"0 1",sep="\t",file=file)
        print(*([""]*X.shape[1]),"class",sep="\t",file=file)
        X.join(y).loc[ids].to_csv(file,sep="\t",header=False,index=False)
# %% Déploiement simulé sur le test
items=a.groupby("CustomerID").StockCode.agg(set)
dist,idx=knn[-1].kneighbors(knn[0].transform(X.loc[te]))
reco=[]
for u,ds,ix in zip(te,dist,idx):
    v=tr[ix]
    votes=Counter(i for j in v for i in sorted(items[j]-items[u]))
    if votes:
        code,n=votes.most_common(1)[0]
        reco.append([u,v[0],ds[0],code,names[code],n])
reco=pd.DataFrame(reco,columns=["CustomerID","Voisin","Distance","Code","Suggestion","Votes"])
print(reco.head(3).to_string(index=False))
out.loc[te].join(reco.set_index("CustomerID")).to_csv("campagne.csv")
print(out.loc[te].groupby("Segment").agg(effectif=("R","size"),alertes=("Arbre",lambda x:(x==0).sum()),absents=("Retour",lambda x:(x==0).sum())))
