"""Collect frozen duplicate-aware OOB study once, keeping all weak-learner evidence."""
from pathlib import Path
import hashlib,json,time,warnings
import numpy as np
from scipy.io import arff
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.preprocessing import StandardScaler
P=Path(__file__).resolve().parents[1]
START=time.monotonic()

def forest(X,y,Xtest,seed,m,out):
 n=len(y);xr=np.repeat(X,m,axis=0);yr=np.repeat(y,m);rng=np.random.default_rng(seed+20000)
 masks=[];trainpred=[];testpred=[]
 for b in range(800):
  assert time.monotonic()-START<1800,'Registeredwalltimecap'
  counts=np.bincount(rng.integers(0,n*m,n*m),minlength=n*m)
  tree=DecisionTreeClassifier(max_features='sqrt',random_state=(seed*10000+b)%2**32)
  tree.fit(xr,yr,sample_weight=counts)
  masks.append(np.packbits(counts>0));trainpred.append(tree.predict(X).astype(np.uint8));testpred.append(tree.predict(Xtest).astype(np.uint8))
  if (b+1)%200==0:print(f'{out.name} {b+1}/800trees',flush=True)
 np.savez_compressed(out,inbag=np.array(masks),trainpred=np.array(trainpred),testpred=np.array(testpred),m=np.array(m))
 return np.array(masks),np.array(trainpred)

def values(masks,preds,y,m):
 absent=~np.unpackbits(masks,axis=1,count=len(y)*m).astype(bool)
 correct=preds==y[None,:]
 rowden=absent.sum(0).reshape(-1,m)
 rownum=(absent*np.repeat(correct,m,axis=1)).sum(0).reshape(-1,m)
 assert (rowden>0).all()
 row=(rownum/rowden).mean(1)
 groupabsent=absent.reshape(800,-1,m).all(2)
 gd=groupabsent.sum(0);gn=(groupabsent*correct).sum(0)
 group=np.divide(gn,gd,out=np.full(len(y),np.nan),where=gd>0)
 sibling=(absent & ~np.repeat(groupabsent,m,axis=1)).sum()
 return row,group,gd,{'row_numerator':rownum.tolist(),'row_denominator':rowden.tolist(),'group_numerator':gn.tolist(),'group_denominator':gd.tolist(),'sibling_contaminated_votes':int(sibling),'ordinary_votes':int(absent.sum())}

def ranking(score,source,eligible=None):
 ids=np.arange(len(score)) if eligible is None else np.flatnonzero(eligible)
 return ids[np.lexsort((np.array(source)[ids],score[ids]))]

def repair(X,noisy,truth,Xtest,ytest,review,seed):
 labels=noisy.copy();labels[review]=truth[review]
 model=LogisticRegression(C=1,max_iter=2000,random_state=seed)
 with warnings.catch_warnings(record=True) as caught:
  warnings.simplefilter('always');model.fit(X,labels)
 pred=model.predict(Xtest).astype(np.uint8)
 return {'accuracy':float((pred==ytest).mean()),'predictions':pred.tolist(),'warnings':[str(w.message) for w in caught]}

def main():
 raw=P/'analysis/results.jsonl';assert not raw.exists(),'Refusetooverwritefirstoutcomes'
 cohorts=json.loads((P/'COHORTS.json').read_text());cache={}
 for meta in json.loads((P/'DATA_RECEIPTS.json').read_text()):
  file=P/f'data/openml-{meta["id"]}.arff';assert hashlib.sha256(file.read_bytes()).hexdigest()==meta['sha256']
  a,_=arff.loadarff(file);cache[meta['id']]=(a,np.unique(a[meta['target']],return_inverse=True)[1])
 with raw.open('x') as output:
  for c in cohorts:
   did,seed=c['dataset'],c['seed'];a,y=cache[did];allX=np.column_stack([a[n] for n in c['columns']]);tr=c['train_source_rows'];te=c['test_source_rows']
   scaler=StandardScaler().fit(allX[tr]);X=scaler.transform(allX[tr]);Xt=scaler.transform(allX[te]);truth=y[tr];yt=y[te];noisy=truth.copy();noisy[c['flipped_train_positions']]=1-noisy[c['flipped_train_positions']]
   flipped=noisy!=truth;base=P/'analysis'/f'{did}-{seed}'
   dm,dp=forest(X,noisy,Xt,seed,1,base.with_name(base.name+'-dedup.npz'));dedup,_,_,dedupcounts=values(dm,dp,noisy,1)
   originalrepair=repair(X,noisy,truth,Xt,yt,[],seed)
   for m in [1,2,4]:
    masks,preds=forest(X,noisy,Xt,seed,m,base.with_name(base.name+f'-m{m}.npz'))
    if m==1:assert np.array_equal(masks,dm) and np.array_equal(preds,dp)
    row,group,gd,counts=values(masks,preds,noisy,m)
    orders={'row':ranking(row,tr),'group':ranking(group,tr,gd>=32),'dedup':ranking(dedup,tr),'random':np.random.default_rng(seed+30000).permutation(1000)}
    policies={}
    for name,order in orders.items():
     review=order[:100];scores={'row':row,'group':group,'dedup':dedup}.get(name)
     policies[name]={'order':order.tolist(),'review':review.tolist(),'reviewed':len(review),'flips_found':int(flipped[review].sum()),'recall':float(flipped[review].sum()/100),'precision':float(flipped[review].mean()) if len(review) else None,'average_precision':float(average_precision_score(flipped,-scores)) if scores is not None and name!='group' else None,'repair':repair(X,noisy,truth,Xt,yt,review,seed)}
    record={'dataset':did,'seed':seed,'multiplicity':m,'row_scores':row.tolist(),'group_scores':[float(x) if np.isfinite(x) else None for x in group],'dedup_scores':dedup.tolist(),'counts':counts,'dedup_counts':dedupcounts,'group_coverage':int((gd>=32).sum()),'policies':policies,'baseline_repair':originalrepair}
    output.write(json.dumps(record,separators=(',',':'))+'\n');output.flush();print(f'Completedblock {did}/{seed}/m{m}',flush=True)
 terminal={'status':'complete','blocks':30,'forests':40,'trees':32000,'elapsed_seconds':time.monotonic()-START,'results_sha256':hashlib.sha256(raw.read_bytes()).hexdigest()}
 (P/'analysis/terminal.json').write_text(json.dumps(terminal,indent=2)+'\n');print('All30blocksterminal',flush=True)
if __name__=='__main__':main()
