"use strict";
const {api,call,message,httpURL,hostOf,bindQuality}=Nova;
const el=id=>document.getElementById(id);
let tab,mediaURL="",currentHost="",job=null,lastChoice=null,other=false,mediaReady=false;
NovaLang.watch(document.body);NovaLang.use("auto");
const config=bindQuality(el("mode"),el("format"),el("quality"),el("format-block"),el("quality-block"),el("quality-info"));
function feedback(s,ok){el("feedback").textContent=s;el("feedback").classList.toggle("error",!ok)}
function connected(status){
 const ok=!!status?.ok;
 el("conn").textContent=ok?"Bağlı":"Bağlı değil";el("conn").classList.toggle("connected",ok);
 el("pair-panel").hidden=ok;el("download-panel").hidden=!ok;el("prefs").hidden=!ok;
 mediaReady=!!status?.media_ready;el("tool-hint").hidden=mediaReady;el("download").disabled=!mediaURL||!mediaReady;
 if(ok){el("overlay").checked=status.overlay!==false;el("site-block").checked=(status.blockedHosts||[]).includes(currentHost)}
}
async function prefStatus(){let s=await message({type:"status"});if(s?.ok)connected(s);else{connected(s);if(s?.error&&!s.error.startsWith("NovaDM Tarayıcı"))feedback(s.error,false)}}
async function restoreLatest(){
 if(tab?.id==null)return;
 const last=await message({type:"latest-job",tabId:tab.id,page:tab.url});
 if(last?.job){other=!!last.other;track(last.job)}
}
async function start(){
 try{
  tab=(await call(api.tabs.query,api.tabs,{active:true,currentWindow:true}))[0];
  if(tab){
   mediaURL=httpURL(tab.url);currentHost=hostOf(tab.url);
   el("page-title").textContent=tab.title||"Geçerli sayfa";el("page-host").textContent=currentHost||"Desteklenmeyen sayfa";
   try{let r=await call(api.tabs.sendMessage,api.tabs,tab.id,{type:"media-source"});if(r?.ok){
     if(r.direct && new URL(r.direct).origin===new URL(tab.url).origin){
       const allow=el("session-allow"),save=el("session-save");
       el("session-box").hidden=false;
       el("session-name").textContent=currentHost+" · "+new URL(r.direct).pathname.split("/").pop();
       allow.onchange=()=>save.disabled=!allow.checked;
       save.onclick=async e=>{
         if(!e.isTrusted||!allow.checked)return;
         allow.checked=false;save.disabled=true;allow.disabled=true;
         feedback("…",true);
         let ok=false;
         try{ok=(await call(api.tabs.sendMessage,api.tabs,tab.id,{type:"session-file",consent:true,url:r.direct}))?.ok}catch{}
         allow.disabled=false;
         feedback(NovaLang.t(ok?"Tarayıcıya gönderildi.":"Dosya alınamadı."),ok);
       };
     }
     mediaURL=r.url||mediaURL;if(r.isAudio){el("mode").value="audio";el("mode").dispatchEvent(new Event("change"))}}}catch{}
  }
  el("site-toggle").hidden=!currentHost;
  await prefStatus();
  await restoreLatest();
 }catch(e){connected(null);feedback(e.message,false)}
}
el("connect").onclick=async()=>{let b=el("connect");b.disabled=true;feedback("Bağlanılıyor…",true);try{let status=await message({type:"pair",code:el("pair").value});if(!status?.ok)throw Error(status?.error||"Bağlanılamadı.");el("pair").value="";await prefStatus();await restoreLatest();feedback("NovaDM ile eşleştirildi.",true)}catch(e){feedback(e.message,false)}finally{b.disabled=false}};
el("pair").addEventListener("keydown",e=>{if(e.key==="Enter")el("connect").click()});
const busy=j=>!other&&Nova.busy(j);
const watcher=Nova.watchJob(()=>tab?.id,j=>{
  job=j;draw();feedback(j.status==="Tamamlandı"?"İndirme tamamlandı.":j.status==="Hata"?j.status:"",j.status!=="Hata")
},error=>feedback(error,false));
const controls=Nova.jobControls(document.querySelector(".job-controls"),watcher);
function draw(){if(!job)return;controls(job);el("job-name").textContent=job.name||"";el("progress-panel").hidden=false;let pct=Math.floor(Math.max(0,Math.min(100,job.progress||0)));el("job-state").textContent=job.status;el("job-percent").textContent=job.indeterminate?"…":pct+"%";el("job-bar").style.width=pct+"%";el("job-speed").textContent=job.speed?(job.speed>=1048576?(job.speed/1048576).toFixed(1)+" MB/sn":Math.round(job.speed/1024)+" KB/sn"):"";el("download").disabled=busy(job)||!mediaReady||!mediaURL;el("repeat").hidden=job.status!=="Tamamlandı"||!lastChoice}
function track(j){watcher.track(j)}
async function download(force=false){let b=el("download");b.disabled=true;feedback("NovaDM açılıyor…",true);try{if(!force||!lastChoice)lastChoice=config();let s=await message({type:"enqueue",tabId:tab?.id,page:tab?.url,job:{kind:"media",url:mediaURL,...lastChoice,force}});if(!s?.ok)throw Error(s?.error||"Gönderilemedi.");other=false;track(s)}catch(e){feedback(e.message,false)}finally{b.disabled=busy(job)||!mediaReady||!mediaURL}}
el("download").onclick=()=>download(false);el("repeat").onclick=()=>download(true);
el("auto-connect").onclick=async()=>{let b=el("auto-connect");b.disabled=true;feedback("NovaDM açılıyor…",true);try{let s=await message({type:"auto-connect"});if(!s?.ok)throw Error(s?.error||"Bağlanılamadı.");connected(s);await restoreLatest();feedback("NovaDM bağlandı.",true)}catch(e){feedback(e.message,false)}finally{b.disabled=false}};
el("disconnect").onclick=async()=>{await message({type:"disconnect"});watcher.track(null);job=null;el("progress-panel").hidden=true;connected(null);feedback("Bağlantı kaldırıldı.",true)};
el("overlay").onchange=async()=>{let res=await message({type:"save-settings",overlay:el("overlay").checked});if(!res?.ok)feedback(res?.error||"Ayar kaydedilemedi.",false)};
el("site-block").onchange=async()=>{let res=await message({type:"save-settings",host:currentHost,blocked:el("site-block").checked});if(!res?.ok)feedback(res?.error||"Ayar kaydedilemedi.",false)};
start();
