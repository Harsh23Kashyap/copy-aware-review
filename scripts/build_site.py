"""Explicit runtime allowlist, including hash-bound derived evidence blocks."""
from pathlib import Path
import hashlib,json,shutil
P=Path(__file__).resolve().parents[1];out=P/'_site'
if out.exists():shutil.rmtree(out)
out.mkdir();names=['index.html','style.css','app.mjs','data.json','data.sha256']+[m['file'] for m in json.loads((P/'site/data.json').read_text())['blocks']]
manifest={}
for name in names:
 assert not Path(name).is_absolute() and '..' not in Path(name).parts
 raw=(P/'site'/name).read_bytes();target=out/name;target.parent.mkdir(exist_ok=True,parents=True);target.write_bytes(raw);manifest[name]=hashlib.sha256(raw).hexdigest()
(out/'publication-manifest.json').write_text(json.dumps({'files':manifest},indent=2)+'\n');print('Built',len(names)+1,'runtimefiles')
