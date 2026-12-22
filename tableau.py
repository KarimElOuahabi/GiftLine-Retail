import json,csv,subprocess
from pathlib import Path
def rows(f):return list(csv.DictReader(open(f+'.csv',encoding='utf8')))
def save(f,t):Path(f).write_text(t,encoding='utf8')
names=['Occasionnels éloignés','Récents','Réguliers en retrait','Fidèles à forte valeur']
actions=['Tester un rappel unique avec les deux porte-clés.','Proposer un deuxième achat autour des herbes.','Réactiver avec un assortiment de marqueurs.','Proposer un réassort sans remise systématique.']
if __name__=='__main__':
 save("Pilotage.html",'''<!doctype html><meta charset=utf-8><title>GiftLine | Pilotage</title><style>
 body{font:18px Segoe UI,Arial;background:#f1f5f6;color:#12324a;margin:0}header{background:#10334b;color:white;padding:22px 5%;font-size:26px}select{float:right;font:18px Segoe UI;padding:5px 12px}main{margin:25px 5%}article{display:flex;gap:18px}section{background:white;flex:1;padding:19px 25px;border-radius:10px}strong{display:block;color:#00776c;font-size:37px}h2{font-size:23px;margin:0 0 15px}p{margin:12px 0}i{display:block;height:12px;background:#0a897b;border-radius:3px}small{color:#476578}table{width:100%;text-align:left;font-size:16px}td{padding:6px;border-bottom:1px solid #dae5e7}article+article{margin:18px 0}</style>
 <header><select id="sel"></select>GiftLine &nbsp; / &nbsp; Priorités de campagne</header><main><div id="view"></div><small>Simulation au 1ᵉʳ septembre 2011 · Échantillon test · Alerte si l’arbre prédit un non-retour · Montants en £</small></main>
 <script>const data='''+json.dumps(rows("campagne"))+''',names='''+json.dumps(names)+''',actions='''+json.dumps(actions)+''',rules='''+json.dumps([rows("regles_"+str(i))[0] for i in range(4)])+''';
 sel.innerHTML=names.map((n,i)=>'<option value="'+i+'">'+n+'</option>').join('');
 function draw(){
 let i=+sel.value,a=data.filter(x=>x.Segment==i),b=a.filter(x=>+x.Arbre==0),r=rules[i];
 view.innerHTML='<article>'+[['Clients',a.length],['Alertes',b.length],['Non-retours observés',a.filter(x=>x.Retour==0).length],['Montant moyen',Math.round(a.reduce((s,x)=>s+ +x.M,0)/a.length)+' £']].map(([l,v])=>'<section>'+l+'<strong>'+v+'</strong></section>').join('')+'</article><article><section><h2>Part signalée par segment</h2>'+names.map((n,j)=>{let z=data.filter(x=>x.Segment==j),v=Math.round(100*z.filter(x=>+x.Arbre==0).length/z.length);return '<p>'+n+' · '+v+' %</p><i style="width:'+v+'%"></i>'}).join('')+'</section><section><h2>'+actions[i]+'</h2><p>'+r.Article+' → '+r.Suite+'</p><small>Lift '+(+r.Lift).toFixed(1)+' · '+r.Paires+' paniers communs</small><h2 style="margin-top:20px">Suggestions KNN</h2><table><tr><th>Client</th><th>Article inédit</th><th>Votes</th></tr>'+(b.length?b:a).slice(0,3).map(x=>'<tr><td>'+x.CustomerID+'</td><td>'+x.Suggestion+'</td><td>'+x.Votes+'/27</td></tr>').join('')+'</table></section></article>'}
 sel.onchange=draw;sel.value=2;draw()</script>''')

