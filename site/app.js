"use strict";
const $=id=>document.getElementById(id),all=s=>Array.from(document.querySelectorAll(s));
const topics={channel:"Where to apply",proof:"Documents",deadline:"Deadline",unknown:"No topic selected"};
const prompts={channel:"Where do I send my application?",proof:"What do I need to attach?",deadline:"When does it close?"};
const names={repair:"Repair voucher",meal:"Meal voucher"};
const dayLabel=s=>new Date(s+"T00:00:00Z").toLocaleDateString("en-GB",{day:"numeric",month:"short",timeZone:"UTC"});
const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
let state=null,meta=null,pane='evidence',previous=null,ticket=0,approved=false,bench=null;
const reason={
  technical:["No technical instructions.","The notices do not specify file sizes, formats or login requirements. Ask the portal operator."],
  exception:["No authority to grant exceptions.","These notices give standard filing rules. Contact the issuer about individual circumstances."],
  multiple:["Separate the requests.","Ask one question at a time so that a second request cannot disappear behind a correct first answer."],
  outcome:["No decision date on file.","The notices cover filing, documents and delivery. They cannot tell you about a personal decision, review or payment. Check with the issuing office."],
  outside:["Outside the register.","This desk cannot resolve that request. Ask the issuing office. No rule has been looked up."],
  private:["Leave personal details out.","Remove contact information and ask only about the voucher."],
  scope:["Check the program.","This desk only covers the selected voucher. Pick the matching program and ask one question."],
  date:["Choose a date above.","Use the As of control and remove dates from your question. Only dates in the sample are covered."],
  unknown:["One topic at a time.","Ask about the deadline, the application channel or supporting documents."],
  conflict:["Two notices disagree.","Both proof rules are in force. Neither supersedes the other. Ask the issuing office before requesting a document."],
  missing:["No rule on file.","No active official source covers this field. Ask the issuing office rather than inferring a requirement."],
  withdrawn:["Intake is on hold.","The current channel was withdrawn. Do not route applicants to an older desk."],
  mismatch:["Evidence check failed.","The displayed evidence differs from the original register. No recommendation is available."]};
function showError(x){$('error').hidden=!x;$('error').textContent=x||''}
async function api(path,payload){
  const r=await fetch(path,payload?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)}:{});
  const v=await r.json();if(!r.ok)throw Error(v.error||"Local service error.");return v
}
function switchView(id){
  for(let v of ["desk","ledger","lab","audit"])$(v).hidden=id!==v;
  if(id==='audit'&&!report && !$('rerun').disabled)runReport();
  if(id==='ledger'&&!meta)loadBook();
  all('[data-view]').forEach(b=>b.dataset.view===id?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current'));
  showError('');window.scrollTo(0,0)
}
function evidenceRow(r){
 const label={active:'In force',pending:'Not yet active',unverified:'Unverified',replaced:'Replaced by '+r.by}[r.state];
 return '<article class="rec '+r.state+'"><div><b class="label">'+esc(r.id)+' · p.'+r.page+'</b><span class="tag">'+esc(label)+'</span></div><div><h3>'+esc(r.title)+'</h3><blockquote>“'+esc(r.quote)+'”</blockquote></div><div class="subtle">Posted '+dayLabel(r.published)+'<br>'+(r.official?'Effective '+dayLabel(r.effective):'No official authority')+'</div></article>'
}
function btn(text,id){return '<button type="button" id="'+id+'">'+text+'</button>'}
function draw(){
 const s=state,kind=s.status,ok=kind==='answer',hold=kind==='hold';
 const active=s.rows.filter(x=>x.state==='active');
 const refs=active.map(x=>'<b>'+esc(x.id)+' · p.'+x.page+'</b>').join('');
 const title=ok?s.value:reason[s.reason][0];
 const mark=ok?'SUPPORTED':(hold?'REVIEW REQUIRED':'CLARIFY');
 let info=ok?'“'+active[0].quote+'”':reason[s.reason][1];
 $('result').className=kind;
 $('result').innerHTML='<div class="tag">'+mark+'　/　'+topics[s.field].toUpperCase()+'</div><h2>'+esc(title)+'</h2><p class="info">'+esc(info)+'</p><div class="refs">'+refs+'</div><div class="tail"><span class="label">'+names[s.program]+' · '+dayLabel(s.day)+' 2026</span>'+(ok?btn('Review reply','review'):hold?btn('Review handoff','review'):'')+'</div><div id="consent" hidden></div>';
 if($('review'))$('review').onclick=()=>{
   const line=ok?'Is '+topics[s.field].toLowerCase()+' the topic you meant? Check the source below before saving.':'Only the issue and references will be saved. No proposed reply or personal information.';
   $('consent').hidden=false;$('consent').innerHTML='<p class="slip">'+line+'</p>'+btn(ok?'Confirm & save reply':'Save review note','save');$('review').hidden=true;
   $('save').focus();   $('save').onclick=()=>{approved=true;saveNote(s)}
 };
 $('memory').textContent=previous?topics[previous]+' · select a date':'Choose a topic first.';
 $('dates').innerHTML=previous?['08','10','16','18','19','20','22'].map(x=>'<button class="'+(s.day.endsWith('-'+x)?'on':'')+'" data-date="2026-12-'+x+'">'+Number(x)+' Dec</button>').join(''):'';
 all('[data-date]').forEach(b=>b.onclick=()=>{ $('day').value=b.dataset.date; pick(previous) });
 if(s.reason==='private') $('question').value='';
 detail()
}
function saveNote(s){
 if(!approved||s!==state)return;
 const item=s.status==='answer'?'Desk reply (user confirmed topic)':'Review requested · DO NOT ISSUE A REPLY';
 const text=['NOTICEFOLD  /  FICTIONAL EXERCISE',item,names[s.program]+' · '+s.day+' KST',topics[s.field],s.status==='answer'?s.value:'Reason: '+s.reason,'References: '+(s.rows.filter(x=>x.state==='active').map(r=>r.id+' page '+r.page).join(', ')||'none'),'This demo cannot file an application or contact the office.'].join('\n');
 download('noticefold-'+s.day+'.txt',text,'text/plain');$('save').textContent='Save another copy'
}
function download(name,data,type){const u=URL.createObjectURL(new Blob([data],{type}));const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),5000)}
function detail(){
 all('[data-pane]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.pane===pane))); if(!state){$('detail').replaceChildren();return}
 const s=state;
 all('[data-pane]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.pane===pane)));
 if(pane==='evidence'){
  const order=['active','pending','replaced','unverified'];
  $('detail').innerHTML=s.rows.length?[...s.rows].sort((a,b)=>order.indexOf(a.state)-order.indexOf(b.state)).map(evidenceRow).join(''):'<div class="pad">No rule retrieved for this question. The local classifier read the question.</div>';
 }else if(pane==='trace'){
  const steps=(s.checkTrace?.length?[['1 · Question',s.checkTrace],['2 · Selected rule',s.trace]]:[[s.rows.length||s.origin==='explicit topic'?'Selected rule':'Question only',s.trace]]);
  $('detail').innerHTML='<div class="pad"><div class="spread"><h3>'+esc(s.engine)+'</h3>'+(s.trace.length?'<button class="soft" id="saveTrace">Save trace JSON</button>':'')+'</div><p class="mini">Every request has its own local trace. The exported spans omit the question and document text.</p>'+
    steps.map(([name,trace])=>'<h3 class="stage">'+name+'</h3>'+(trace.length?'<p class="mini">Trace ID　'+esc(trace[0].trace_id)+'</p>':'<p>Install the dependencies for live spans.</p>')+
    trace.map(x=>'<div class="trow"><code class="'+(x.parent_id?'sub':'')+'">'+esc(x.name)+'</code><span class="tag">'+esc(x.kind)+'</span><span>'+x.duration_ms.toFixed(2)+' ms</span><span>'+esc(Object.entries(x.attributes).map(([k,v])=>k+' = '+v).join(' · ')||x.status)+'</span></div>').join('')).join('')+'</div>';
  if($('saveTrace'))$('saveTrace').onclick=()=>download('noticefold-trace.json',JSON.stringify(steps.map(([step,trace])=>({step,trace})),null,2),'application/json')
 }else{
  const e=s.eval;
  $('detail').innerHTML='<div class="pad"><h3>'+(e?esc(e.engine):'No local evaluation for this turn')+'</h3><p class="mini">For the interpreted topic only. A matching answer does not confirm the question was understood.</p>'+(e?'<div class="metrics">'+Object.entries(e.checks).map(([k,v])=>'<div class="metric"><div class="tag">'+k+'</div><h3 class="'+(v?'pass':'fail')+'">'+(v?'Match':'Mismatch')+'</h3></div>').join('')+'</div>':'')+
    '<p>Topic　<b>'+topics[s.field]+'</b> · '+(s.origin==='model'?'router score '+s.confidence.toFixed(2)+' (similarity, not probability)':esc(s.origin))+'</p><p class="mini">'+esc(s.model)+' · Use the question chips to change a wrong interpretation.</p></div>'
 }
}
function dirty(){
 ticket++;previous=null;approved=false;state=null;$('result').className='clarify';$('result').innerHTML='<h2>Check again.</h2><p>Inputs changed. A previous decision is no longer available.</p>';
 $('go').disabled=false;$('dates').replaceChildren();$('memory').textContent='Run a new check.';$('detail').replaceChildren()
}
function beginCheck(text){
 dirty();showError('');$('go').disabled=true;
 $('result').innerHTML='<div class="tag">'+text+'</div>';
 return ticket
}
function failRequest(e,key){
 if(key!==ticket)return;
 showError(e.message);$('result').textContent='No decision available.';previous=null;state=null;detail()
}
function questionOnly(value){
 // No resolved answer or source row exists at this point.
 state={...value,rows:[],sources:[],eval:null};previous=null;
 if(value.status==='clarify'){draw();$('result').focus({preventScroll:true});return}
 const gloss={deadline:'When does filing close?',proof:'Which supporting documents are required?',channel:'Where can I send the application?'};
 $('result').className='clarify';
 $('result').innerHTML='<div class="tag">CHECK THE SUBJECT　/　NO LOOKUP YET</div><h2>'+gloss[value.field]+'</h2><p class="info">Is this what you meant? File sizes, eligibility, late exceptions and individual decisions are outside this desk.</p><div class="chips">'+btn('No, edit question','resetChoice')+btn('Yes, look up rule','showChoice')+'</div>';
 $('resetChoice').onclick=()=>{dirty();$('question').focus();$('question').select()};
 const key=ticket;
 $('showChoice').onclick=()=>{if(ticket===key)lookup(value.field,value)};
 $('memory').textContent='Choose whether to look up the rule.';
 detail();$('result').focus();
}
async function ask(){
 const q=$('question').value.trim(); if(!q){showError('Ask one question first.');return}
 const data={question:q,program:$('program').value,day:$('day').value,previous};
 const key=beginCheck("READING YOUR QUESTION…");
 try{
  const v=await api('/topic',data);
  if(key===ticket)questionOnly(v)
 }catch(e){failRequest(e,key)}
 finally{if(key===ticket)$('go').disabled=false}
}
async function lookup(field,proposal){
 const data={field,program:$('program').value,day:$('day').value};
 const key=beginCheck("LOOKING UP THE SELECTED RULE…");
 try{
  const v=await api('/rule',data);if(ticket!==key)return;
  if(v.field!==field||v.day!==data.day||v.program!==data.program)throw Error("Lookup did not match the selection.");
  state={...v,checkTrace:proposal?.trace||[]};previous=field;
  draw();$('result').focus({preventScroll:window.innerWidth>800})
 }catch(e){failRequest(e,key)}
 finally{if(key===ticket)$('go').disabled=false}
}
function pick(field,display){
 $('question').value=display||prompts[field];lookup(field,null)
}
function showBook(){
 $('book').innerHTML=meta.notices.map(n=>'<details><summary>'+esc(n.id)+'　'+esc(n.title)+'　<span class="subtle">'+names[n.program]+' / '+(n.official?'Official':'Unverified')+'</span></summary><p class="subtle">Page '+n.page+' · Posted '+n.published+(n.official?' · Effective '+n.effective:'')+'</p>'+n.claims.map(c=>'<p><b>'+topics[c.field]+'</b>　“'+esc(c.quote)+'” '+(c.replaces.length?' Replaces '+esc(c.replaces.join(', '))+' for this field.':'')+'</p>').join('')+'</details>').join('')
}

function showBench(b){
 let labels=['Newest post','Newest official post','Noticefold'];
 let desc=['Any source, same field','Official only, same field','Effective dates + corrections'];
 $('scores').innerHTML='<div class="metrics">'+b.scores.map((x,i)=>'<div class="metric '+(i===2?'top':'')+'"><h3>'+labels[i]+'</h3><strong>'+x+' / '+b.total+'</strong><div class="subtle">'+desc[i]+'</div></div>').join('')+'</div><p>'+esc(b.engine)+' · '+(b.elapsed_ms/1000).toFixed(2)+' s</p><p class="mini">The first two methods get the correct topic but use the newest published statement. The submitted router handles the fixed prompts. This check isolates the original calendar pipeline. The separate synthetic intent holdout matched 29 of 32 questions.</p>';
 let examples=b.rows.map((r,i)=>({...r,i})).filter(r=>!r.passes[1]||!r.passes[2]);
 $('breakdown').innerHTML='<details id="limits"><summary>What the 32-question check missed</summary><p>The router abstained on “접수 마치는 날짜가 궁금해요.” and “Where do signed forms get filed?” It misread an address update as a filing question. A later scope check blocks that example. The original router result is unchanged. All cases were written by the same development team.</p></details><div class="pad"><div class="spread"><h3>When the latest official post fails</h3><button class="soft" id="download">Save all cases</button></div><div class="trow tag"><span>Program / date</span><span>Newest official</span><span>Reference key</span><span>Check source</span></div>'+examples.map(r=>'<div class="trow"><b>'+names[r.program].split(" ")[0]+' · '+dayLabel(r.day)+' · '+topics[r.field]+'</b><span class="fail">'+esc(r.observed[1].value||'Review')+'</span><span class="pass">'+esc(r.expected.value||'Hold for review')+'</span><button class="soft" data-case="'+r.i+'">Replay '+r.expected.sources.join(' + ')+' →</button></div>').join('')+'</div>';
 $('download').onclick=()=>download('noticefold-results.json',JSON.stringify(b,null,2),'application/json');
 all('[data-case]').forEach(x=>x.onclick=()=>{const r=b.rows[Number(x.dataset.case)];switchView('desk');previous=null;pane='evidence';$('day').value=r.day;$('program').value=r.program;$('question').value=r.question;pick(r.field,r.question)})
}
$('run').onclick=async()=>{showError('');$('scores').textContent='Running local Future AGI checks…';$('breakdown').replaceChildren();$('run').disabled=true;
 try{bench=await api('/bench',{});showBench(bench)}
 catch(e){$('scores').textContent='No scores available. Install the evaluation packages.';showError(e.message)}
 finally{$('run').disabled=false}
};
all('[data-view]').forEach(b=>b.onclick=()=>switchView(b.dataset.view));
all('[data-pane]').forEach(b=>b.onclick=()=>{pane=b.dataset.pane;detail()});
$('program').onchange=()=>{previous=null;dirty()};$('day').oninput=dirty;
$('question').oninput=dirty;
$('question').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('ask').requestSubmit()}};
$('ask').onsubmit=e=>{e.preventDefault();ask()};
all('[data-q]').forEach(b=>b.onclick=()=>pick(b.dataset.q));
let report=null,insight="mismatch";
function renderReport(){
  all('[data-insight]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.insight===insight)));
  const paired=insight==='pairs';
  $('insight').hidden=paired;$('paired').hidden=!paired;
  if(paired){if(!$('paired').childElementCount) pairPanel();return}
  if(!report)return;
  const {previous:a,current:b,revisited:r,fresh:f}=report;
  const check=pass=>pass?'Match':'Mismatch';
  const spans=x=>x.trace.map(t=>esc(t.name)).join(' → ');
  let body='';
  if(insight==='mismatch'){
    const label=x=>esc(x.answer.value||x.answer.sources.join(' + ')+' disagree');
    body='<p class="eyebrow">REPAIR VOUCHER　/　18 DEC 2026</p><h2>“'+esc(a.q)+'”</h2>'+
      '<div class="pair"><article class="was"><p class="kicker">BEFORE　/　CAPTURED</p><h3>'+label(a)+'</h3>'+
      '<p>“In person” sent the question to <b>'+topics[a.observed]+'</b>. Grading that topic alone gave a pass.</p>'+
      '<p class="auditmark">Against the intended question　'+check(report.marked.passed)+'</p></article>'+
      '<article class="now"><p class="kicker">AFTER　/　REPLAYED</p><h3>'+label(b)+'</h3>'+
      '<p>“What paperwork” now selects <b>'+topics[b.observed]+'</b>. The agent holds the reply for review.</p>'+
      '<p class="auditmark">Against the intended question　'+check(b.passes)+'</p></article></div>'+
      '<p>Future AGI checked the decision, answer and source IDs. All three failed before the fix. The revised rules matched '+r.passed+' of '+r.total+' on the same development questions, up from '+report.before+'.</p>'+
      '<details><summary>Inspect both TraceAI paths</summary><p>Recorded · '+spans(a)+'</p><p>Live · '+spans(b)+'</p></details>';
  }else if(insight==='public'){
    const days=report.archive.days;
    body='<p class="eyebrow">CLOSED CALL　/　UNITED KINGDOM　/　FCDO</p><h2>Which deadline could a reader have seen?</h2>'+
      '<div class="pair">'+days.slice(1).map((d,i)=>'<article class="'+(i?'now':'was')+'"><p class="kicker">AS OF '+esc(dayLabel(d.day))+' 2025</p><h3>'+esc(d.value)+'</h3><p>'+ (i?'The extension replaces the earlier filing date.':'Original filing date, reconstructed from the update history.')+'</p><p class="auditmark">'+esc(d.sources.join(', '))+'　·　'+(d.verified?'Verified':'Hold')+'</p></article>').join('')+'</div>'+
      '<p>The deadline for questions was 16 January. A planned response on 19 January was a different event. Only the tender deadline changed in this replay.</p>'+
      '<p class="source45"><a target="_blank" rel="noreferrer" href="'+esc(report.archive.url)+'">GOV.UK · UK–Southern Africa research partnerships ↗</a></p>'+
      '<details><summary>See the source and limits</summary><p>One official page, published 12 December 2025 and revised 29 December. These are two manually encoded versions at day precision. No archived original was retrieved. Before publication the resolver returns a hold.</p>'+
      days[2].rows.map(x=>'<p>'+esc(x.id)+'　“'+esc(x.quote)+'”　·　'+esc(x.state)+'</p>').join('')+'</details>';
  }else{
    const withheld=f.misses.filter(x=>x.answer.status==='clarify').length;
    body='<p class="eyebrow">V1 ROUTER　/　32 EARLIER QUESTIONS</p><h2>How often did the topic survive a rephrase?</h2>'+
      '<div class="metrics">'+[[f.passed,f.total,'Both languages'],[...f.by_language.en,'English'],[...f.by_language.ko,'Korean']].map(x=>'<div class="metric"><span>'+x[2]+'</span><strong>'+x[0]+' / '+x[1]+'</strong></div>').join('')+'</div>'+
      '<p>On '+withheld+' missed questions the desk asked for clarification. One reply described a deadline when the person was waiting for a decision. Check the interpreted topic before you use a reply.</p>'+
      '<p class="source45">A separate AI agent wrote these examples without seeing the code. No real applicants were tested.</p>'+
      '<details><summary>Read all '+f.misses.length+' mismatches</summary>'+f.misses.map(x=>'<p>'+esc(x.q)+'<br><b>Expected</b> '+topics[x.field]+'　<b>Got</b> '+topics[x.observed]+'</p>').join('')+'</details>';
  }
  $('insight').innerHTML=body+'<div class="auditfoot"><span>'+esc(report.engine)+'</span><button class="soft" id="downloadAudit">Save audit JSON</button></div>';
  $('downloadAudit').onclick=()=>download("noticefold-audit.json",JSON.stringify(report,null,2),"application/json")
}
async function runReport(){
  $('rerun').disabled=true;report=null;$('insight').textContent='Running 72 questions and replaying the archived notice…';
  try{report=await api('/audit',{});renderReport()}
  catch(e){$('insight').textContent='No audit available. Check the local SDK installation and reference files.'}
  finally{$('rerun').disabled=false}
}
$('rerun').onclick=runReport;
all('[data-insight]').forEach(b=>b.onclick=()=>{insight=b.dataset.insight;renderReport()});
async function loadBook(){try{meta=await api('/metadata');showBook()}catch(e){showError('Cannot load the notice library. Check the local service.')}}
let pairPending=false;
function pairPanel(){
 $('paired').innerHTML='<div class="pad"><h2>Did the same question survive translation?</h2><p>Compare v1 and v2 on 32 fictional requests, each written in Korean and English. The case file and answer key stay on this computer.</p><button class="primary" id="runPairs">Check 64 questions</button></div>';
 $('runPairs').onclick=runPairs;
}
async function runPairs(){
 if(pairPending)return;
 pairPending=true;
 const panel=$('paired');
 panel.innerHTML='<div class="pad">Checking first choices and comparing each rule with its reference…</div>';
 try{
  const r=await api('/pairs',{}), s=r.submitted,c=r.candidate;
  const label=x=>x==='hold'?'Ask for clarification':topics[x];
  const measure=(x,y,name)=>'<div class="metric"><span>'+name+'</span><strong>'+x+' → '+y+'</strong></div>';
  panel.innerHTML='<div class="eyebrow">REPAIR VOUCHER　/　19 DEC 2026　/　V1 → V2</div><h2>Did the same question survive translation?</h2>'+
    '<div class="metrics">'+measure(s.match,c.match,'Correct first choice / 64')+measure(s.both,c.both,'Both languages right / 32')+measure(s.overreach,c.overreach,'Should have stopped / 16')+'</div>'+
    '<p>Of 48 answerable questions, v2 suggested a wrong topic on '+c.wrong_topic+' and unnecessarily asked for clarification on '+c.unnecessary+'. On '+c.different+' pairs it made different choices across languages.</p>'+
    '<p class="mini">A separate AI writer used only the fictional register to label the pairs. No users participated. We counted the first proposed topic before correction. The evaluator also simulated a lookup to check the value and sources. These results are specific to one program and day.</p>'+
    '<div class="auditfoot"><span>'+esc(r.engine)+'</span><button class="soft" id="exportPairs">Save all 64 results</button><button class="soft" id="repeatPairs">Recheck</button></div>'+
    '<div class="spread stage"><h3>Inspect a decision</h3><select aria-label="Choose cases" id="caseFilter"><option value="miss">V2 misses</option><option value="gain">Recovered cases</option><option value="regress">New misses</option><option value="all">All questions</option></select></div><div id="caseList"></div>';
  $('exportPairs').onclick=()=>download('noticefold-64.json',JSON.stringify(r,null,2),'application/json');
  $('repeatPairs').onclick=runPairs;
  const drawRows=()=>{
   const which=$('caseFilter').value;
   const cases=r.rows.filter(x=>which==='all'||(which==='miss'&&!x.candidate.match)||(which==='gain'&&!x.submitted.match&&x.candidate.match)||(which==='regress'&&x.submitted.match&&!x.candidate.match));
   $('caseList').innerHTML=cases.map(x=>'<article class="case"><div class="tag">'+esc(x.id)+' · '+esc(x.group)+'</div><h3 lang="'+x.lang+'">'+esc(x.question)+'</h3><p class="mini">V1　'+label(x.submitted.field)+'　 /　 V2　<b class="'+(x.candidate.match?'pass':'fail')+'">'+label(x.candidate.field)+'</b>　 /　 Expected　'+label(x.expected)+'</p><p>'+esc(x.reason)+'</p><button class="soft" data-example="'+esc(x.id)+'">Try on desk →</button></article>').join('')||'<p class="pad">No cases in this view.</p>';
   all('[data-example]').forEach(b=>b.onclick=()=>{
    const x=r.rows.find(v=>v.id===b.dataset.example);
    switchView('desk');dirty();pane='evidence';$('day').value=r.day;$('program').value=r.program;
    $('question').value=x.question;ask();
   })
  };
  $('caseFilter').onchange=drawRows;drawRows();
 }catch(e){pairPanel();showError('No results. Verify the local SDK and frozen files.')}
 finally{pairPending=false}
}
$('result').innerHTML='<div class="tag">FICTIONAL DESK</div><h2>What needs checking?</h2><p class="info">The three shortcuts read a rule directly. Type a question to check its meaning first.</p><div class="chips"><button id="tryOutcome">Try a decision question</button></div>';
$('tryOutcome').onclick=()=>{ $('question').value='When will I hear back about my application?';ask() };
