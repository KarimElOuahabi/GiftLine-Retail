# GiftLine – Analyse des achats en ligne
Karim El Ouahabi, EMSI Tanger, 5IIR DDSIT, 2026–2027.

[Rapport du projet](Rapport_GiftLine.pdf) · [Notebook exécuté](GiftLine.ipynb) · [Workflow Orange](GiftLine.ows)

Le projet suit la méthode CRISP-DM. Apriori repère les produits achetés ensemble. K-means répartit les clients en quatre groupes sur les indicateurs RFM. Un arbre de décision et KNN estiment ensuite le retour des clients après le 31 août 2011.

Sur les 410 non-retours du test, l’arbre en détecte 349 et KNN en détecte 257. La comparaison complète figure dans [scores.csv](scores.csv).

## Reproduire les calculs
Utiliser Python 3.11 et placer l’archive du cours online_retail.zip contenant online_retail.csv à la racine du projet. Source des données [UCI Online Retail](https://doi.org/10.24432/C5BW33). Les fichiers individuels restent dans le dossier de remise.

```sh
python -m pip install -r requirements.txt
python analyse.py
python verifier.py
python tableau.py
```

Ouvrir Pilotage.html pour explorer les recommandations. Le notebook permet aussi de réaliser les calculs cellule par cellule.

## Comparaison dans Orange
Dans Orange 3.39, ouvrir GiftLine.ows à côté des fichiers train.tab et test.tab produits par l’analyse. Si nécessaire, sélectionner ces deux fichiers dans les widgets File. Dans Test externe, choisir la classe 0 pour le non-retour. Le script controle_orange.py s’exécute dans l’environnement Orange.

![Workflow Orange](Orange.png)
