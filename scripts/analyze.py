"""Registered paired analysis of terminal first outcomes; no tuning."""
from pathlib import Path
import json,numpy as np
P=Path(__file__).resolve().parents[1]
rows=[json.loads(s) for s in (P/'analysis/results.jsonl').read_text().splitlines()]
assert len(rows)==30
primary=[r['policies']['dedup']['flips_found']-r['policies']['row']['flips_found'] for r in rows if r['multiplicity']==4]
assert len(primary)==10
rng=np.random.default_rng(1729);d=np.array(primary);boot=d[rng.integers(0,10,(10000,10))].mean(1)
out={'primary':{'difference_found_per100reviews':float(d.mean()),'paired_ci95':np.quantile(boot,[.025,.975]).tolist(),'paired_blocks':primary,'scope':'Descriptive overlapping-split bootstrap, not independent population CI'},'cohorts':{}}
for did in [722,44080]:
 for m in [1,2,4]:
  subset=[r for r in rows if r['dataset']==did and r['multiplicity']==m];entry={'blocks':len(subset),'policies':{}}
  for name in ['row','group','dedup','random']:
   ps=[r['policies'][name] for r in subset]
   entry['policies'][name]={'mean_flips_found':float(np.mean([p['flips_found'] for p in ps])),'found_by_seed':[p['flips_found'] for p in ps],'mean_reviewed':float(np.mean([p['reviewed'] for p in ps])),'mean_repaired_accuracy':float(np.mean([p['repair']['accuracy'] for p in ps])),'mean_baseline_accuracy':float(np.mean([r['baseline_repair']['accuracy'] for r in subset])),'mean_average_precision':float(np.mean([p['average_precision'] for p in ps])) if name in ['row','dedup'] else None}
  entry['mean_group_coverage']=float(np.mean([r['group_coverage'] for r in subset]));entry['group_coverage_by_seed']=[r['group_coverage'] for r in subset]
  entry['sibling_vote_fraction']=sum(r['counts']['sibling_contaminated_votes'] for r in subset)/sum(r['counts']['ordinary_votes'] for r in subset)
  out['cohorts'][f'{did}-m{m}']=entry
out['lr_warnings']=sum(len(p['repair']['warnings']) for r in rows for p in r['policies'].values())
(P/'analysis/summary.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
