"""Fetch pinned research inputs and verify bytes; keep raw features local."""
from pathlib import Path
import json,hashlib,urllib.request
P=Path(__file__).resolve().parents[1];(P/'data').mkdir(exist_ok=True)
for m in json.loads((P/'DATA_RECEIPTS.json').read_text()):
 path=P/f'data/openml-{m["id"]}.arff'
 if not path.exists():
  temp=path.with_suffix('.arff.part')
  with urllib.request.urlopen(m['url'],timeout=60) as response,temp.open('xb') as output:
   while chunk:=response.read(1024*1024):output.write(chunk)
  assert hashlib.sha256(temp.read_bytes()).hexdigest()==m['sha256'];temp.rename(path)
 assert hashlib.sha256(path.read_bytes()).hexdigest()==m['sha256']
print('VerifiedbothARFFsources;nodatarepublishinglicenseinferred')
