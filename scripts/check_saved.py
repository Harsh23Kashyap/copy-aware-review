"""Dependency-free saved evidence/projection gate; no fitted-model execution."""
from pathlib import Path
import json,hashlib,math
P=Path(__file__).resolve().parents[1]
for f,h in json.loads((P/'SCIENTIFIC_SEALS.json').read_text())['files'].items():assert hashlib.sha256((P/f).read_bytes()).hexdigest()==h,f
rows=[json.loads(s) for s in (P/'analysis/results.jsonl').read_text().splitlines()];assert len(rows)==30
cohorts={(c['dataset'],c['seed']):c for c in json.loads((P/'COHORTS.json').read_text())}
index=json.loads((P/'site/data.json').read_text());assert len(index['blocks'])==30
assert hashlib.sha256((P/'site/data.json').read_bytes()).hexdigest()==(P/'site/data.sha256').read_text().strip()
lookup={(r['dataset'],r['seed'],r['multiplicity']):r for r in rows}
for meta in index['blocks']:
 raw=(P/'site'/meta['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==meta['sha256'];block=json.loads(raw)
 r=lookup[(meta['dataset'],meta['seed'],meta['copies'])];c=cohorts[(meta['dataset'],meta['seed'])];m=r['multiplicity'];flips=set(c['flipped_train_positions']);assert len(flips)==100
 assert len(set(c['train_source_rows']))==1000 and not set(c['train_source_rows'])&set(c['test_source_rows'])
 assert len(block['groups'])==1000
 for i,g in enumerate(block['groups']):
  n=r['counts']['row_numerator'][i];d=r['counts']['row_denominator'][i];assert len(n)==len(d)==m and all(0<=a<=b<=800 and b>0 for a,b in zip(n,d))
  assert abs(sum(a/b for a,b in zip(n,d))/m-r['row_scores'][i])<1e-12
  gn=r['counts']['group_numerator'][i];gd=r['counts']['group_denominator'][i];assert 0<=gn<=gd<=800
  assert r['group_scores'][i]==(gn/gd if gd else None)
  dn=r['dedup_counts']['row_numerator'][i][0];dd=r['dedup_counts']['row_denominator'][i][0];assert 0<=dn<=dd<=800 and dd>0
  assert r['dedup_scores'][i]==dn/dd
  assert g['source_row']==c['train_source_rows'][i] and g['injected_flip']==(i in flips)
  assert g['truth'] in [0,1] and g['observed']==(1-g['truth'] if i in flips else g['truth'])
  for k in ['row_score','group_score','dedup_score']:assert g[k]==r[k+'s'][i]
  assert g['group_votes']==gd and g['row_votes']==sum(d) and g['sibling_votes']==sum(d)-m*gd
 assert block['group_coverage']==sum(v>=32 for v in r['counts']['group_denominator'])
 assert sum(g['sibling_votes'] for g in block['groups'])==r['counts']['sibling_contaminated_votes']
 for name,p in block['policies'].items():
  reference=r['policies'][name]
  for k,v in p.items():assert v==(reference['repair']['accuracy'] if k=='repair_accuracy' else reference[k])
  if name!='random':
   values=r[{'row':'row_scores','group':'group_scores','dedup':'dedup_scores'}[name]]
   ids=[i for i in range(1000) if name!='group' or r['counts']['group_denominator'][i]>=32]
   expected=sorted(ids,key=lambda i:(values[i],c['train_source_rows'][i]));assert p['order']==expected
  else:assert sorted(p['order'])==list(range(1000))
  assert p['review']==p['order'][:100] and p['reviewed']==len(p['review'])
  found=len(flips&set(p['review']));assert p['flips_found']==found and p['recall']==found/100
  assert p['precision']==(found/len(p['review']) if p['review'] else None)
summary=json.loads((P/'analysis/summary.json').read_text());delta=[r['policies']['dedup']['flips_found']-r['policies']['row']['flips_found'] for r in rows if r['multiplicity']==4]
assert delta==summary['primary']['paired_blocks'] and sum(delta)/len(delta)==summary['primary']['difference_found_per100reviews']
assert index['summary']==summary and index['raw_sha256']==hashlib.sha256((P/'analysis/results.jsonl').read_bytes()).hexdigest()
print('Validated30blocks/30000groups,allpolicies/projections,and48scientificseals;notfreshmodeltraining')
