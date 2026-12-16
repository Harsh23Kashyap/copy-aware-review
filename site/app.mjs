const $ = id => document.getElementById(id);
const labels = {row:'Row OOB',group:'Whole-group OOB',dedup:'Deduplicated reference',random:'Random review'};
const notes = {
  row:'Score each copy when that copy is absent, then average scores within its source group. Sibling copies may remain in training.',
  group:'Use only trees that excluded every copy. Groups with fewer than 32 eligible votes remain unscored and unreviewed.',
  dedup:'A separately fitted reference with one row per source group. Its inputs and scores are reused across copy settings.',
  random:'A fixed random source-group ordering. It does not use model scores or injected-flip labels.'
};
const key = 'copy-review-state-v1';
let index, block, evidenceHash, dataset=722, seed=20261217, copies=4, policy='row', budget=100, selected=0;
let draft='', saved='', undo='', queue=[], generation=0, timer, phase=-1, observer;
const cache = new Map();
const esc = v => String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct = n => n==null?'Undefined':`${(n*100).toFixed(2)}%`;
async function checked(url, expected) {
  const response = await fetch(url,{cache:'no-store'});
  if (!response.ok) throw Error(`Saved evidence unavailable (${response.status}).`);
  const bytes = await response.arrayBuffer();
  const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).map(x=>x.toString(16).padStart(2,'0')).join('');
  if (digest!==expected) throw Error('Evidence checksum differs. Review controls remain unavailable.');
  return JSON.parse(new TextDecoder().decode(bytes));
}
function saveState() {
  try {localStorage.setItem(key,JSON.stringify({dataset,seed,copies,policy,budget,selected,note:saved}));return true;}
  catch {$('note-status').textContent='Storage unavailable. Export your review to keep it.';return false;}
}
function stop() {clearInterval(timer);timer=undefined;if($('play'))$('play').textContent='Play explanation';}
function stage(n) {
  phase=n;document.querySelectorAll('.stage').forEach((e,i)=>e.classList.toggle('active',i===n));
  $('stage-status').textContent=n<0?'All three policies shown.':`Stage ${n+1} of 3: ${['row held out','whole group held out','deduplicated reference'][n]}.`;
}
function currentMeta() {return index.blocks.find(m=>m.dataset===dataset&&m.seed===seed&&m.copies===copies);}
function renderQueue() {
  const order=block.policies[policy].order,query=$('search').value.trim();
  const candidates=order.length?order:block.groups.map((_,i)=>i);
  queue=candidates.filter(i=>String(block.groups[i].source_row).includes(query));
  $('group').innerHTML=queue.map(i=>`<option value="${i}">Row ${block.groups[i].source_row}</option>`).join('');
  if(!queue.includes(selected)&&queue.length)selected=queue[0];
  $('group').value=String(selected);$('group').disabled=!queue.length;
  $('previous').disabled=queue.indexOf(selected)<=0;$('next').disabled=queue.indexOf(selected)<0||queue.indexOf(selected)>=queue.length-1;
  $('queue-status').textContent=order.length?`${queue.length} matching groups in the frozen ordering.`:`No groups eligible for review. ${queue.length} unscored groups available to inspect.`;
}
function renderGroup() {
  if(!queue.length){$('group-heading').textContent='No matching source row';$('group-details').replaceChildren();$('group-note').textContent='Change or clear the search to inspect saved evidence.';$('sibling-bar').style.width='0%';return;}
  const g=block.groups[selected],fraction=g.row_votes?g.sibling_votes/g.row_votes:0;
  $('group-heading').textContent=`Source row ${g.source_row}`;
  const items=[['Ordinary row-OOB score',g.row_score.toFixed(4)],['Whole-group score',g.group_votes>=32?g.group_score.toFixed(4):'Abstain (<32 votes)'],['Deduplicated score',g.dedup_score.toFixed(4)],['Whole-group votes',`${g.group_votes} / 800`],['Ordinary votes, all copies',g.row_votes],['Votes with a sibling present',`${g.sibling_votes} (${pct(fraction)})`],['Observed label',block.classes[g.observed]],['Original fixture label',block.classes[g.truth]],['Injected flip?',g.injected_flip?'Yes · known fixture':'No · known fixture']];
  $('group-details').innerHTML=items.map(([k,v])=>`<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('');
  $('sibling-bar').style.width=`${100*fraction}%`;
  $('group-note').textContent='Scores are mean weak-learner correctness, not error probabilities. Fixture labels are shown for evaluation; the ranking never receives them.';
}
function renderCurve() {
  function points(name){const order=block.policies[name].order;let found=0;return Array.from({length:101},(_,b)=>{if(b&&b<=order.length)found+=Number(block.groups[order[b-1]].injected_flip);return `${45+b*4.3},${215-found*1.7}`;}).join(' ');}
  const selectedOrder=block.policies[policy].order;
  const found=selectedOrder.slice(0,budget).reduce((s,i)=>s+Number(block.groups[i].injected_flip),0);
  $('curve').innerHTML=`<path d="M45 20V215H480" fill="none" stroke="currentColor"/><path d="M45 130H480M45 45H480" stroke="currentColor" opacity=".2"/><polyline points="${points('dedup')}" fill="none" stroke="var(--good)" stroke-width="3" stroke-dasharray="7 5"/>${selectedOrder.length?`<polyline points="${points(policy)}" fill="none" stroke="var(--gold)" stroke-width="3"/><circle cx="${45+budget*4.3}" cy="${215-found*1.7}" r="5" fill="var(--warn)"/>`:'<text x="65" y="80">Selected policy abstains: 0 reviews</text>'}<text x="10" y="218">0</text><text x="5" y="133">50</text><text x="0" y="48">100</text><text x="40" y="245">0 reviews</text><text x="385" y="245">100 reviews</text>`;
  $('curve').setAttribute('aria-label',`${labels[policy]} finds ${found} injected flips in ${Math.min(budget,selectedOrder.length)} actual reviews at requested budget ${budget}. Deduplicated comparison shown.`);
}
function render() {
  if(!block)return;
  $('dataset').value=String(dataset);$('seed').value=String(seed);$('budget').value=String(budget);$('budget-value').textContent=String(budget);
  document.querySelectorAll('[data-copies]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.copies)===copies)));
  $('policies').innerHTML=Object.entries(labels).map(([k,n])=>`<button data-policy="${k}" aria-pressed="${k===policy}">${n}</button>`).join('');
  $('policy-note').textContent=notes[policy];
  const chosen=block.policies[policy],review=chosen.order.slice(0,budget),found=review.reduce((s,i)=>s+Number(block.groups[i].injected_flip),0);
  $('metrics').innerHTML=`<div><strong>${review.length}</strong>actual reviews</div><div><strong>${found} / 100</strong>injected flips found</div><div><strong>${review.length?pct(found/review.length):'Undefined'}</strong>review precision</div>`;
  const allVotes=block.groups.reduce((s,g)=>s+g.row_votes,0),siblings=block.groups.reduce((s,g)=>s+g.sibling_votes,0);
  $('coverage-note').textContent=`Whole-group evidence ≥32 votes: ${block.group_coverage}/1000 groups. Ordinary votes with a sibling in training: ${pct(siblings/allVotes)}.${policy==='group'&&!chosen.order.length?' This policy abstains; no clean-record conclusion follows.':''}`;
  $('repair').textContent=`Separate fixed-100-review experiment: heldout accuracy after oracle repair ${pct(chosen.repair_accuracy)}; noisy baseline ${pct(block.baseline_accuracy)}. ${chosen.reviewed} groups actually reviewed. This saved repair result does not change with the descriptive budget slider.`;
  renderQueue();renderGroup();renderCurve();
}
async function loadBlock() {
  const mine=++generation;stop();$('loaded-block').hidden=true;$('load-error').hidden=true;$('load-status').textContent='Checking selected block…';
  try {
    const meta=currentMeta();if(!meta)throw Error('Selected block is absent.');
    let value=cache.get(meta.file);
    if(!value){value=await checked(meta.file,meta.sha256);cache.set(meta.file,value);}
    if(mine!==generation)return;
    if(value.groups.length!==1000||value.dataset!==dataset||value.seed!==seed||value.copies!==copies)throw Error('Selected evidence structure differs.');
    block=value;$('loaded-block').hidden=false;render();$('load-status').textContent=`Evidence checksum verified: ${dataset===722?'pol':'electricity'}, split ${seed}, ${copies} ${copies===1?'copy':'copies'}.`;
  } catch(error){if(mine!==generation)return;block=undefined;$('load-error').hidden=false;$('error-text').textContent=error.message;$('load-status').textContent='Evidence unavailable.';}
}
function bind() {
  $('theme').onclick=()=>{document.body.classList.toggle('light');$('theme').textContent=document.body.classList.contains('light')?'Dark appearance':'Light appearance';};
  $('retry').onclick=()=>index?loadBlock():load();
  $('dataset').onchange=e=>{dataset=Number(e.target.value);selected=0;loadBlock();};
  $('seed').onchange=e=>{seed=Number(e.target.value);selected=0;loadBlock();};
  $('copies').onclick=e=>{const b=e.target.closest('[data-copies]');if(b){copies=Number(b.dataset.copies);loadBlock();}};
  $('policies').onclick=e=>{const b=e.target.closest('[data-policy]');if(b){policy=b.dataset.policy;selected=0;render();}};
  $('budget').oninput=e=>{budget=Number(e.target.value);render();};
  $('search').oninput=()=>{renderQueue();renderGroup();};
  $('group').onchange=e=>{selected=Number(e.target.value);renderQueue();renderGroup();};
  $('previous').onclick=()=>{const i=queue.indexOf(selected);if(i>0){selected=queue[i-1];renderQueue();renderGroup();}};
  $('next').onclick=()=>{const i=queue.indexOf(selected);if(i>=0&&i<queue.length-1){selected=queue[i+1];renderQueue();renderGroup();}};
  $('note').value=draft;$('note').oninput=e=>draft=e.target.value;
  $('save-note').onclick=()=>{undo=saved;saved=draft;if(saveState())$('note-status').textContent='Review saved locally.';};
  $('undo-note').onclick=()=>{const v=saved;saved=undo;undo=v;draft=saved;$('note').value=draft;if(saveState())$('note-status').textContent='Previous saved note restored.';};
  $('clear-note').onclick=()=>{undo=saved;draft=saved='';$('note').value='';if(saveState())$('note-status').textContent='Note cleared. Undo can restore it.';};
  $('export').onclick=()=>{
    const meta=currentMeta(),p=block.policies[policy],review=p.order.slice(0,budget);
    const memo={study:'Copy Review',scope:index.scope,index_sha256:evidenceHash,block_sha256:meta.sha256,raw_sha256:index.raw_sha256,dataset,seed,copies,policy,requested_budget:budget,actual_reviews:review.length,flips_found:review.filter(i=>block.groups[i].injected_flip).length,source_group:queue.length?block.groups[selected]:null,review_note:draft,repair_experiment:{fixed_requested_budget:100,actual_reviews:p.reviewed,accuracy:p.repair_accuracy,baseline:block.baseline_accuracy},limits:['Synthetic flips and exact copies','Overlapping source-group splits','Abstention is not clean-record evidence','No automatic real label repair','Saved replay, not live training']};
    const url=URL.createObjectURL(new Blob([JSON.stringify(memo,null,2)+'\n'],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=`copy-review-${dataset}-${seed}-m${copies}-${policy}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);$('note-status').textContent='Review JSON prepared for download.';
  };
  $('play').onclick=()=>{if(timer){stop();return;}if(matchMedia('(prefers-reduced-motion: reduce)').matches){stage((phase+1)%3);return;}stage(0);$('play').textContent='Pause explanation';timer=setInterval(()=>{if(phase>=2){stop();return;}stage(phase+1);},1000);};
  $('step').onclick=()=>{stop();stage((phase+1)%3);};$('reset').onclick=()=>{stop();stage(-1);};
  observer?.disconnect();observer=new IntersectionObserver(entries=>{if(!entries[0].isIntersecting)stop();});observer.observe($('mechanism'));
}
async function load() {
  $('retry').disabled=true;
  try {
    const response=await fetch('data.sha256',{cache:'no-store'});if(!response.ok)throw Error('Evidence checksum unavailable.');
    evidenceHash=(await response.text()).trim();index=await checked('data.json',evidenceHash);
    if(index.blocks.length!==30)throw Error('Incomplete evidence index.');
    try {const s=JSON.parse(localStorage.getItem(key)||'null');if(s){dataset=[722,44080].includes(s.dataset)?s.dataset:722;seed=Number.isInteger(s.seed)&&s.seed>=20261217&&s.seed<=20261221?s.seed:20261217;copies=[1,2,4].includes(s.copies)?s.copies:4;policy=s.policy in labels?s.policy:'row';budget=Number.isInteger(s.budget)&&s.budget>=0&&s.budget<=100?s.budget:100;selected=Number.isInteger(s.selected)&&s.selected>=0&&s.selected<1000?s.selected:0;saved=draft=typeof s.note==='string'?s.note:'';}}catch{}
    $('controls').hidden=false;bind();await loadBlock();
  } catch(error){$('load-error').hidden=false;$('error-text').textContent=error.message;$('load-status').textContent='Evidence unavailable.';}
  finally {$('retry').disabled=false;}
}
bind();
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change',stop);
document.addEventListener('study:restore',()=>{stop();bind();if(block)render();});
load();
