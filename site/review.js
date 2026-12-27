"use strict";
const $ = id=>document.getElementById(id);
const esc = x=>String(x).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const label = {channel:"Filing channel",proof:"Documents",deadline:"Deadline",unknown:"Clarify"};
let results, active="blind", current="B36-en", ticket=0;
const sets=["blind","development"];
async function api(url, data){
 const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
 const v=await r.json();if(!r.ok)throw Error(v.error||"No run available.");return v
}
function summary(){
 const {before:b,after:a,improved,regressed}=results[active].summary;
 for(const n of sets)$(n).setAttribute("aria-pressed",String(n===active));
 $("delta").textContent=improved+" improved   /   "+regressed+" regressed   ·   "+(a.n-a.intent)+" still missed";
 const stats=[
 ["First choice matched","intent",a.n,"EN "+a.en+"/"+a.pairs+"  ·  KO "+a.ko+"/"+a.pairs],
 ["Both languages right","both",a.pairs,"Same request, two versions"],
 ["Offered a rule out of scope","overreach",a.unsupported,"Should have asked for detail"],
 ["Unnecessary stops","abstain",a.n-a.unsupported,"A single field could help"]];
 $("numbers").innerHTML=stats.map(([t,key,n,s])=>'<div class="stat">'+t+'<b>'+b[key]+' → '+a[key]+' / '+n+'</b><small>'+s+'</small></div>').join("");
}
function card(v,x){
 const a=x.answer;
 const detail=x.lookups?esc(a.value||a.status)+" · "+esc(a.sources.join(" / ")):"No rule retrieved";
 const own=x.own===null?"No rule to grade":x.own?"Rule matched":"Rule failed";
 return '<article class="version '+(x.intent?"":"miss")+'"><h3>'+v+'　'+label[x.field]+'</h3><p>'+detail+'</p><small>'+own+'　/　<b>'+(x.intent?"Question matched":"Question missed")+'</b></small></article>'
}
function choose(id,move=false){
 ticket++;current=id;
 const name=id.startsWith("B")?"blind":"development";
 if(name!==active){active=name;summary();list()}
 const r=results[name].rows.find(x=>x.id===id);
 $("code").textContent=id+"　/　"+(name==="blind"?"Unseen":"Development");
 $("turn").lang=r.lang;$("turn").textContent=r.question;
 $("expected").textContent="Expected action　"+label[r.expected];
 $("versions").innerHTML=card("v2",r.before)+card("v3",r.after);
 $("traces").hidden=true;$("traces").replaceChildren();
 $("replay").disabled=false;
 $("mate").textContent=r.lang==="ko"?"English version":"한국어 보기";
 const notes={"B36-en":"The flyer points to a volunteer. Only the official portal is in force.",
 "B23-ko":"Two requests. The proposed deadline leaves the document question unanswered.",
 "P17-en":"A valid portal address tells us nothing about a file size limit.",
 "B02-en":"A different way to ask about file size still slips through."};
 $("comment").textContent=notes[id]||"Simulation only. The evaluator accepts each proposed topic without correcting it.";
 if(move)$("case").scrollIntoView({block:"start"})
}
function list(){
 const rows=results[active].rows.filter(({before:b,after:a})=>({
  errors:!a.intent,false:!a.intent&&a.own,wins:!b.intent&&a.intent,loss:b.intent&&!a.intent,all:true
 })[$("filter").value]);
 $("count").textContent="Questions ("+rows.length+")";
 $("rows").innerHTML=rows.map(r=>'<button class="item" data-id="'+esc(r.id)+'"><span>'+esc(r.id)+'</span><span lang="'+r.lang+'">'+esc(r.question)+'</span><span>'+label[r.after.field]+' →</span></button>').join("")||"<p>No cases in this view.</p>";
 for(const b of $("rows").children)if(b.dataset.id)b.onclick=()=>{choose(b.dataset.id,true);$("replay").focus({preventScroll:true})}
}
function trace(v,s){
 const group=(label,spans)=>spans.length?'<code>'+label+' · '+esc(spans[0].trace_id.slice(0,12))+'</code>'+spans.map(x=>'<div><span>'+esc(x.name)+'</span><span>'+x.duration_ms.toFixed(2)+' ms</span></div>').join(""):"<code>No lookup</code>";
 return '<article><h3>'+v+'　'+(s.complete?"Pass":"Fail")+'</h3><p>'+Object.entries(s.checks).map(([k,b])=>k+" "+(b?"✓":"×")).join(" · ")+'</p>'+group("Intake",s.intakeTrace)+group("Rule",s.ruleTrace)+'</article>'
}
$("replay").onclick=async()=>{
 const t=++ticket;
 $("replay").disabled=true;
 try{
 const x=await api("/walk",{id:current});if(t!==ticket)return;
 $("traces").innerHTML='<h2>TraceAI　/　'+esc(x.id)+'</h2><p>Checks compare the outcome with the intended request. A stop expects clarification and empty evidence.</p><div>'+trace("v2",x.before)+trace("v3",x.after)+'</div>'
 }catch(e){if(t!==ticket)return;$("traces").textContent=e.message}
 $("traces").hidden=false;$("traces").focus({preventScroll:true});$("traces").scrollIntoView({block:"nearest"});$("replay").disabled=false
};
$("mate").onclick=()=>choose(current.slice(0,-2)+(current.endsWith("ko")?"en":"ko"));
$("loss").onclick=()=>choose("B23-ko");$("pdf").onclick=()=>choose("P17-en");
$("filter").onchange=list;
$("blind").onclick=()=>choose("B36-en");$("development").onclick=()=>choose("P17-en");
async function run(){
 ticket++;$("run").disabled=true;$("results").hidden=true;
 $("status").textContent="Scoring 160 fictional questions twice with Future AGI on this computer…";
 try{
  results=await api("/study",{});
  $("status").textContent="Future AGI · local run complete. Scores compare v2 → v3. We simulate accepting the first suggestion without editing it.";
  $("results").hidden=false;summary();list();choose(current)
 }catch(e){$("status").textContent=e.message}
 finally{$("run").disabled=false}
}
$("run").onclick=run;run();
