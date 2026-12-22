import Orange,importlib
from Orange.data import Table
from Orange.preprocess import Normalize
from Orange.classification import KNNLearner, TreeLearner
from Orange.evaluation import TestOnTestData
from sklearn.metrics import confusion_matrix,roc_auc_score,f1_score
train,test=map(Table,["train.tab","test.tab"])
print(train.domain,len(train),len(test))
ev=TestOnTestData(train,test,[TreeLearner(max_depth=3,min_samples_leaf=30,min_samples_split=5,sufficient_majority=.95,binarize=True),KNNLearner(n_neighbors=27,metric="euclidean",weights="uniform")],preprocessor=Normalize())
for p,b in zip(ev.predicted,ev.probabilities):
 print(confusion_matrix(test.Y,p),roc_auc_score(test.Y,b[:,1]),f1_score(test.Y,p,pos_label=0))
