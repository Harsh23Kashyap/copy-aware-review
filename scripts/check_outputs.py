"""Independent saved-mask/count/ranking/holdout validator. No collector imports."""
from pathlib import Path
import hashlib,json
import numpy as np
from scipy.io import arff
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import StandardScaler
P=Path(__file__).resolve().parents[1]
assert json.loads((P/'analysis/terminal.json').read_text())['status']=='complete'
rows=[json.loads(s) for s in (P/'analysis/results.jsonl').read_text().splitlines()]
cohorts={(c['dataset'],c['seed']):c for c in json.loads((P/'COHORTS.json').read_text())}
assert len(rows)==30 and len({(r['dataset'],r['seed'],r['multiplicity']) for r in rows})==30
cache={};checked_trees=0
for meta in json.loads((P/'DATA_RECEIPTS.json').read_text()):
 file=P/f'data/openml-{meta["id"]}.arff';assert hashlib.sha256(file.read_bytes()).hexdigest()==meta['sha256']
 a,_=arff.loadarff(file);cache[meta['id']]=(a,np.unique(a[meta['target']],return_inverse=True)[1])
for r in rows:
 did,seed,m=r['dataset'],r['seed'],r['multiplicity'];c=cohorts[(did,seed)];source=c['train_source_rows'];a,all_y=cache[did]
 Xall=np.column_stack([a[n] for n in c['columns']]);X=Xall[source];test=Xall[c['test_source_rows']]
 assert not set(map(tuple,X))&set(map(tuple,test))
 truth=all_y[source];noisy=truth.copy();noisy[c['flipped_train_positions']]=1-noisy[c['flipped_train_positions']];flips=noisy!=truth;assert flips.sum()==100
 groups=[];groupcounts=[];scores=[];num=[];den=[];contaminated=0;votes=0
 base=P/'analysis'/f'{did}-{seed}'
 with np.load(base.with_name(base.name+f'-m{m}.npz')) as z:
  inbag=np.unpackbits(z['inbag'],axis=1,count=1000*m).astype(bool);pred=z['trainpred'];testpred=z['testpred']
  assert inbag.shape==(800,1000*m) and pred.shape==(800,1000) and testpred.shape==(800,3000)
  for g in range(1000):
   absent=~inbag[:,g*m:(g+1)*m];correct=pred[:,g]==noisy[g];d=absent.sum(0);n=(absent&correct[:,None]).sum(0);assert (d>0).all()
   scores.append(float(np.mean(n/d)));num.append(n.tolist());den.append(d.tolist())
   whole=absent.all(1);gd=int(whole.sum());gn=int((whole&correct).sum());groups.append(gn/gd if gd else None);groupcounts.append(gd)
   assert r['counts']['group_numerator'][g]==gn
   contaminated+=int((absent&~whole[:,None]).sum());votes+=int(absent.sum())
  assert np.array_equal(num,r['counts']['row_numerator']) and np.array_equal(den,r['counts']['row_denominator'])
  assert np.allclose(scores,r['row_scores'],rtol=0,atol=0)
  assert groups==r['group_scores'] and groupcounts==r['counts']['group_denominator']
  assert contaminated==r['counts']['sibling_contaminated_votes'] and votes==r['counts']['ordinary_votes']
  # Independently recreate first/last tree for each row forest from public APIs.
  scaler=StandardScaler().fit(X);xs=scaler.transform(X);xt=scaler.transform(test);xr=np.repeat(xs,m,axis=0);yr=np.repeat(noisy,m)
  rng=np.random.default_rng(seed+20000)
  for b in range(800):
   counts=np.bincount(rng.integers(0,1000*m,1000*m),minlength=1000*m)
   if b in [0,799]:
    tree=DecisionTreeClassifier(max_features='sqrt',random_state=(seed*10000+b)%2**32);tree.fit(xr,yr,sample_weight=counts)
    assert np.array_equal(tree.predict(xs),pred[b]);assert np.array_equal(tree.predict(xt),testpred[b]);checked_trees+=1
 with np.load(base.with_name(base.name+'-dedup.npz')) as z:
  absent=~np.unpackbits(z['inbag'],axis=1,count=1000).astype(bool);corr=z['trainpred']==noisy[None,:]
  n=(absent&corr).sum(0);d=absent.sum(0);dedup=n/d
  assert np.array_equal(n.reshape(-1,1),r['dedup_counts']['row_numerator'])
  assert np.array_equal(d.reshape(-1,1),r['dedup_counts']['row_denominator'])
  assert np.allclose(dedup,r['dedup_scores'],rtol=0,atol=0)
  if m==1:
   with np.load(base.with_name(base.name+'-m1.npz')) as other:
    for key in ['inbag','trainpred','testpred']:assert np.array_equal(z[key],other[key])
 coverage=int(sum(x>=32 for x in groupcounts));assert coverage==r['group_coverage']
 for name,p in r['policies'].items():
  if name=='random':order=np.random.default_rng(seed+30000).permutation(1000)
  else:
   v={'row':np.array(scores),'dedup':dedup,'group':np.array([v if v is not None else np.nan for v in groups])}[name]
   ids=np.flatnonzero(np.array(groupcounts)>=32) if name=='group' else np.arange(1000)
   order=ids[np.lexsort((np.array(source)[ids],v[ids]))]
  assert order.tolist()==p['order'] and order[:100].tolist()==p['review']
  reviewed=order[:100];found=int(flips[reviewed].sum());assert found==p['flips_found'] and len(reviewed)==p['reviewed']
  assert p['recall']==found/100
  pred=np.array(p['repair']['predictions']);assert len(pred)==3000 and float((pred==all_y[c['test_source_rows']]).mean())==p['repair']['accuracy']
 for name,score in [('row',np.array(scores)),('dedup',dedup)]:
  # Average precision grouped by tied thresholds, independently of sklearn.metrics.
  detection=-score;thresholds=sorted(set(detection),reverse=True);last=0.;ap=0.
  for t in thresholds:
   chosen=detection>=t;tp=int(flips[chosen].sum());recall=tp/100
   ap+=(recall-last)*tp/int(chosen.sum());last=recall
  assert abs(ap-r['policies'][name]['average_precision'])<1e-12
 b=r['baseline_repair'];assert float((np.array(b['predictions'])==all_y[c['test_source_rows']]).mean())==b['accuracy']
summary=json.loads((P/'analysis/summary.json').read_text())
paired=np.array([r['policies']['dedup']['flips_found']-r['policies']['row']['flips_found'] for r in rows if r['multiplicity']==4])
assert paired.tolist()==summary['primary']['paired_blocks']
assert float(paired.mean())==summary['primary']['difference_found_per100reviews']
rng=np.random.default_rng(1729);ci=np.quantile(paired[rng.integers(0,10,(10000,10))].mean(1),[.025,.975])
assert ci.tolist()==summary['primary']['paired_ci95']
for key,value in summary['cohorts'].items():
 did,m=key.split('-m');subset=[r for r in rows if r['dataset']==int(did) and r['multiplicity']==int(m)]
 for name,v in value['policies'].items():
  assert v['found_by_seed']==[r['policies'][name]['flips_found'] for r in subset]
  assert v['mean_flips_found']==float(np.mean(v['found_by_seed']))
  assert v['mean_repaired_accuracy']==float(np.mean([r['policies'][name]['repair']['accuracy'] for r in subset]))
report={'passed':True,'blocks':30,'recomputed_group_scores':30000,'row_tree_replays':checked_trees,'full_retraining':False,'scope':'Independent rawmask/predictioncount/rankingandheldoutaccuracychecks;first/lasttreesof30rowforestsretrained(60/32000trees). Same sklearnprimitives; not independent full ensemble retraining.','results_sha256':hashlib.sha256((P/'analysis/results.jsonl').read_bytes()).hexdigest()}
(P/'analysis/independent-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
