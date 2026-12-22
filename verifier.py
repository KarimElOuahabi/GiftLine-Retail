"""Contrôles indépendants sur les exports, sans bibliothèque externe."""
import csv, gzip
from collections import Counter, defaultdict
from pathlib import Path
def lire(nom):
    with open(nom+'.csv',encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
test=lire('campagne')
clients=lire('clients')
assert len(test)==len({r['CustomerID'] for r in test})==995
assert {r['CustomerID'] for r in test}=={r['CustomerID'] for r in clients if r['Lot']=='test'}
assert len(clients)==len({r['CustomerID'] for r in clients})==3314
print('Clients distincts :',len(clients),'   Test :',len(test))
for s in lire('scores'):
    modele=s['']
    m=Counter(r['Retour']+str(int(float(r[modele]))) for r in test)
    assert all(m[k]==int(s[k]) for k in ('00','01','10','11'))
    print(modele, [m[k] for k in ('00','01','10','11')])
for i in range(4):
    g=[r for r in test if int(r['Segment'])==i]
    print('Segment',i,' : effectif, alertes, absences détectées, fausses alertes, absences manquées')
    a=[r for r in g if float(r['Arbre'])==0]
    ok=sum(r['Retour']=='0' for r in a)
    print(len(g),len(a),ok,len(a)-ok,sum(r['Retour']=='0' for r in g)-ok)
paniers=defaultdict(set)
historique=defaultdict(set)
futur=defaultdict(set)
avec_date=[]
with gzip.open('ventes.csv.gz','rt',encoding='utf8',newline='') as f:
    for ligne in csv.DictReader(f):
        client,code,date=ligne['CustomerID'],ligne['StockCode'],ligne['InvoiceDate'][:10]
        if date<'2011-09-01':
            if ligne['Country']=='France':paniers[ligne['InvoiceNo']].add(code)
            if client:historique[client].add(code)
        elif client:
            futur[client].add(code)
            if client=='17554':avec_date.append(date)
assert all(int(r['Retour'])==int(r['CustomerID'] in futur) for r in clients)
for r in lire('regles_France'):
    x,y=r['X'],r['Y']
    nx=sum(x in b for b in paniers.values())
    ny=sum(y in b for b in paniers.values())
    xy=sum({x,y}<=b for b in paniers.values())
    assert xy==int(r['Paires']) and abs(xy*len(paniers)/(nx*ny)-float(r['Lift']))<1e-8
print('Paniers français :',len(paniers),'  Règles vérifiées :',len(lire('regles_France')))
rec=[r for r in test if r['Code']]
assert all(r['Code'] not in historique[r['CustomerID']] for r in rec)
hits=[r for r in rec if r['Code'] in futur[r['CustomerID']]]
print('Suggestions, achats correspondants, clients revenus avec suggestion :',len(rec),len(hits),sum(int(r['Retour']) for r in rec))
print('Client 17554 : premier réachat',min(avec_date),'  Achat du produit 23245 :', '23245' in futur['17554'])
