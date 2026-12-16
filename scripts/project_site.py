"""Publish derived source-group audit values, never raw feature vectors."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy.io import arff
P=Path(__file__).resolve().parents[1]
cohorts={(c['dataset'],c['seed']):c for c in json.loads((P/'COHORTS.json').read_text())}
raw=[json.loads(s) for s in (P/'analysis/results.jsonl').read_text().splitlines()]
labels={}
for meta in json.loads((P/'DATA_RECEIPTS.json').read_text()):
 a,_=arff.loadarff(P/f'data/openml-{meta["id"]}.arff');labels[meta['id']]=np.unique(a[meta['target']],return_inverse=True)
blocks=[]
for r in raw:
 did,seed=r['dataset'],r['seed'];c=cohorts[(did,seed)];classes,y=labels[did];flip=set(c['flipped_train_positions']);m=r['multiplicity'];groups=[]
 for i,source in enumerate(c['train_source_rows']):
  truth=int(y[source]);noisy=1-truth if i in flip else truth;votes=sum(r['counts']['row_denominator'][i]);whole=r['counts']['group_denominator'][i]
  groups.append({'source_row':source,'truth':truth,'observed':noisy,'injected_flip':i in flip,'row_score':r['row_scores'][i],'group_score':r['group_scores'][i],'dedup_score':r['dedup_scores'][i],'group_votes':whole,'row_votes':votes,'sibling_votes':votes-m*whole})
 policies={name:{k:v for k,v in p.items() if k!='repair'}|{'repair_accuracy':p['repair']['accuracy']} for name,p in r['policies'].items()}
 blocks.append({'dataset':did,'seed':seed,'copies':m,'classes':[x.decode() for x in classes],'groups':groups,'policies':policies,'group_coverage':r['group_coverage'],'baseline_accuracy':r['baseline_repair']['accuracy']})
(P/'site/blocks').mkdir(exist_ok=True)
index=[]
for block in blocks:
 name=f"blocks/{block['dataset']}-{block['seed']}-m{block['copies']}.json"
 rawblock=(json.dumps(block,separators=(',',':'))+'\n').encode();(P/'site'/name).write_bytes(rawblock)
 index.append({k:block[k] for k in ['dataset','seed','copies']}|{'file':name,'sha256':hashlib.sha256(rawblock).hexdigest()})
data={'blocks':index,'summary':json.loads((P/'analysis/summary.json').read_text()),'raw_sha256':hashlib.sha256((P/'analysis/results.jsonl').read_bytes()).hexdigest(),'scope':'30 saved blocks, two datasets, five overlapping splits,100syntheticflips/1000traininggroups;exactcopiesonly','schema':1}
b=(json.dumps(data,separators=(',',':'))+'\n').encode();(P/'site/data.json').write_bytes(b);(P/'site/data.sha256').write_text(hashlib.sha256(b).hexdigest()+'\n');print(len(b),hashlib.sha256(b).hexdigest())
