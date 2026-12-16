"""Freeze source groups and disjoint prospective splits before any fit."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy.io import arff
P=Path(__file__).resolve().parents[1]
receipts=json.loads((P/'DATA_RECEIPTS.json').read_text());cohorts=[]
for meta in receipts:
 path=P/f'data/openml-{meta["id"]}.arff';assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256']
 a,m=arff.loadarff(path);target=meta['target']
 columns=[n for n in a.dtype.names if n!=target and a.dtype[n].kind in 'fiu']
 X=np.column_stack([a[n] for n in columns]);classes,y=np.unique(a[target],return_inverse=True)
 values,first,inverse,counts=np.unique(X,axis=0,return_index=True,return_inverse=True,return_counts=True)
 assert np.isfinite(X).all() and len(classes)==2
 for g in np.flatnonzero(counts>1):assert len(np.unique(y[inverse==g]))==1
 for seed in range(20261217,20261222):
  order=np.random.default_rng(seed).permutation(len(first));train=order[:1000];test=order[1000:4000]
  flips=sorted(np.random.default_rng(seed+10000).choice(1000,100,replace=False).tolist())
  cohorts.append({'dataset':meta['id'],'seed':seed,'columns':columns,'train_source_rows':first[train].tolist(),'test_source_rows':first[test].tolist(),'flipped_train_positions':flips,'source_group_count':len(first),'grouping':'np.unique sorted exact numeric vectors; representative lowest original row'})
(P/'COHORTS.json').write_text(json.dumps(cohorts,indent=2)+'\n')
print('Frozen10cohorts,1000training/3000holdoutgroupsand100flipspercohort;nofits')
