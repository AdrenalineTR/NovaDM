"use strict";
(() => {
 const {api,message,mediaPage,resolveMedia,VIDEO,AUDIO,BITRATES,sourceFormats}=Nova;
 if(["127.0.0.1","localhost"].includes(location.hostname))return;
 let enabled=true,blocked=[],host,root,trigger,menu,statusBox,notice,bar,repeat,open=false,
     currentJob=null,lastChoice=null,controls,lastURL=location.href,activeRequest=false,repositionPending=false,restoreGeneration=0;
 const youtube=/(^|\.)youtube\.com$/.test(location.hostname);
 const feed=()=>youtube&&!mediaPage(location.href);
 let preview=null,drag=null,moved=null,skipClick=false;
 const cardSelector="ytd-rich-item-renderer,ytd-video-renderer,ytd-grid-video-renderer,ytd-compact-video-renderer,yt-lockup-view-model,ytd-reel-item-renderer";
 const thumbSelector="ytd-thumbnail,yt-thumbnail-view-model,a#thumbnail,.yt-lockup-view-model__content-image,ytd-video-preview,#video-preview";
 function previewAt(target,x,y){
  const card=target.closest(cardSelector);
  const area=target.closest(thumbSelector)||card?.querySelector(thumbSelector)||target.closest("video");
  if(!area)return null;
  const r=area.getBoundingClientRect();
  if(r.width<80||r.height<48||x<r.left||x>r.right||y<r.top||y>r.bottom)return null;
  const link=area.closest("a[href]")||area.querySelector("a[href*='/watch'],a[href*='/shorts/'],a[href*='/live/']")||
    card?.querySelector("a[href*='/watch'],a[href*='/shorts/'],a[href*='/live/']");
  if(!link){
   // YouTube can overlay a transient player on the original thumbnail.
   const old=preview?.area.getBoundingClientRect();
   return old&&x>=old.left&&x<=old.right&&y>=old.top&&y<=old.bottom?preview:null;
  }
  const u=new URL(link.href,location.href);
  if(u.origin!==location.origin||!mediaPage(u.href))return null;
  return {area,url:u.href,link};
 }
 function selectPreview(e){
  if(!enabled||blocked.includes(location.hostname)||!feed()||open||drag||e.target===host||!e.target?.closest)return;
  const next=previewAt(e.target,e.clientX,e.clientY);
  if(next?.area===preview?.area&&next?.url===preview?.url)return;
  if(!next&&preview){
   const r=preview.area.getBoundingClientRect();
   if(moved||(e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom))return;
  }
  preview=next;schedulePlace();
 }
 if(youtube){
  document.addEventListener("pointerover",selectPreview,true);
  document.addEventListener("pointermove",selectPreview,true);
  document.addEventListener("pointerout",e=>{
   if(!e.relatedTarget&&!moved&&!drag&&!open&&feed()){preview=null;schedulePlace()}
  },true);
 }
 function bindDrag(){
  trigger.addEventListener("dragstart",e=>e.preventDefault());
  trigger.addEventListener("pointerdown",e=>{
   if(e.button!==0||!e.isPrimary)return;
   skipClick=false;
   if(!preview&&!mediaPage(location.href))return;
   const r=host.getBoundingClientRect();
   trigger.setPointerCapture(e.pointerId);
   drag={id:e.pointerId,x:e.clientX,y:e.clientY,left:r.left,top:r.top,previous:moved};
  });
  function move(e){
   if(!drag||drag.id!==e.pointerId)return;
   const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
   if(!skipClick&&Math.hypot(dx,dy)<5)return;
   if(!skipClick&&open)setOpen(false);
   skipClick=true;
   moved={x:drag.left+dx,y:drag.top+dy};
   host.classList.add("dragging");
   schedulePlace();
  }
  function finish(e){
   if(!drag||drag.id!==e.pointerId)return;
   if(e.type==="pointercancel")moved=drag.previous;
   else if(e.type==="pointerup")move(e);
   drag=null;
   host.classList.remove("dragging");schedulePlace();
  }
  trigger.addEventListener("pointermove",move);
  for(const type of ["pointerup","pointercancel","lostpointercapture"])trigger.addEventListener(type,finish);
 }
 // Inline players can live outside the original card. Match by screen position.
 function captions(r){
  const selector=".ytp-subtitles-button,.ytp-caption-button,#closed-caption-toggle,#caption-toggle,#caption-button,#captions-button,#subtitles-button,[aria-label*=subtít i],[aria-label*=legenda i],[aria-label*=subtitl i],[aria-label*=caption i],[aria-label*=altyaz i],[aria-label*=untertitel i],[aria-label*=sous-titre i],[aria-label*=субтитр i],[aria-label*=sottotit i],[aria-label=CC i],[title=CC i],[title*=caption i],[title*=altyaz i]";
  for(const node of document.querySelectorAll(selector)){
   const el=node.closest("button,[role=button]")||node;
   const box=el.getBoundingClientRect();
   const center=box.left+box.width/2;
   if(box.width<8||box.width>88||box.height<8||box.height>80||
      center<r.left+r.width/2||center>r.right+2||box.top<r.top-2||box.top>r.top+r.height*.7)continue;
   if(el.checkVisibility&&!el.checkVisibility({visibilityProperty:true,opacityProperty:true}))continue;
   return {x:center-20,y:box.bottom+6};
  }
  // Fallback for icon-only preview controls without accessible labels.
  let last=null;
  for(const el of document.querySelectorAll("ytd-video-preview button, #video-preview button, #inline-preview-player button, ytd-thumbnail button, yt-thumbnail-view-model button")){
   const b=el.getBoundingClientRect(),cx=b.left+b.width/2;
   if(b.width>=16&&b.width<=56&&b.height>=16&&b.height<=56&&cx>=r.right-62&&cx<=r.right&&b.top>=r.top&&b.top<=r.top+85&&(!last||b.bottom>last.bottom))last=b;
  }
  return last?{x:last.left+last.width/2-20,y:last.bottom+6}:{x:r.right-48,y:r.top+Math.min(104,Math.max(4,r.height-46))};
 }
 function pick(){
  if(feed()&&preview)return {direct:"",url:preview.url,found:true,page:location.href,isAudio:false,element:preview.area};
  const list=[...document.querySelectorAll("video,audio")].filter(m=>m.currentSrc||m.src||m.querySelector("source"));
  const visible=list.filter(m=>{const r=m.getBoundingClientRect();return r.width>80&&r.height>40&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth});
  visible.sort((a,b)=>{const A=a.getBoundingClientRect(),B=b.getBoundingClientRect();return B.width*B.height-A.width*A.height});
  const m=visible[0]||list[0],src=m?.currentSrc||m?.src||m?.querySelector("source")?.src||"";
  return {direct:Nova.directSource(src),found:!!m||mediaPage(location.href),url:resolveMedia(location.href,src),page:location.href,isAudio:m?.tagName==="AUDIO",element:visible[0]||null};
 }
 const pageKey=()=>location.href.split("#")[0];
 const busy=Nova.busy;
 const watcher=Nova.watchJob(()=>undefined,j=>{
   currentJob=j;renderStatus();
   if(j.status==="Tamamlandı")flash("İndirme tamamlandı.",true);
   else if(j.status==="Hata")flash("İndirme hatası. Ayrıntıyı NovaDM'den kontrol et.",false);
   else notice.textContent="";
 },error=>flash(error,false));
 function speed(v){return v>=1048576?(v/1048576).toFixed(1)+" MB/sn":v>=1024?Math.round(v/1024)+" KB/sn":v?Math.round(v)+" B/sn":""}
 function place(p){
  if(!host)return;
  const r=p.element?.getBoundingClientRect(),w=youtube?40:trigger?.offsetWidth||150,h=youtube?40:trigger?.offsetHeight||33;
  let x=r?Math.max(8,Math.min(innerWidth-w-8,r.right-w-10)):Math.max(8,innerWidth-w-18);
  let y=r?Math.max(8,Math.min(innerHeight-h-8,r.top+8)):Math.max(8,innerHeight-h-20);
  if(preview&&r&&!moved){
   const anchor=captions(r);
   x=anchor.x;y=anchor.y;
  }
  if(youtube&&moved){x=moved.x;y=moved.y}
  if(preview||youtube&&moved){
   x=Math.max(4,Math.min(innerWidth-w-4,x));
   y=Math.max(4,Math.min(innerHeight-h-4,y));
  }
  host.style.setProperty("width",youtube?"40px":"auto","important");
  host.style.setProperty("height",youtube?"40px":"auto","important");
  // Anchor the icon itself, independent of the translated text width.
  const expandLeft=x+w/2>innerWidth/2;
  host.classList.toggle("expand-left",expandLeft);
  host.style.setProperty("--space",(expandLeft?x+w-4:innerWidth-x-4)+"px");
  if(youtube){
   // Measure without constraining the text, including its outside padding.
   const label=trigger.querySelector(".preview-label");
   const status=trigger.querySelector(".state");
   const contentWidth=Math.max(label.scrollWidth,status.scrollWidth);
   host.style.setProperty("--fit",(46+contentWidth)+"px");
  }
  host.style.setProperty("left",x+"px","important");host.style.setProperty("top",y+"px","important");
  host.style.setProperty("--px",x+"px");
  const leftRoom=x+w,rightRoom=innerWidth-x;
  host.classList.toggle("left",youtube?expandLeft:leftRoom>rightRoom&&innerWidth>660);
  host.classList.toggle("compact",innerWidth<660||Math.max(leftRoom,rightRoom)<570);
  host.classList.toggle("above",y>innerHeight-340);
  let full=document.fullscreenElement;
  if(full&&full.tagName!=="VIDEO"&&full.tagName!=="AUDIO"&&!full.contains(host))full.appendChild(host);
  else if(!full&&host.parentNode!==document.documentElement)document.documentElement.appendChild(host);
 }
 function resetPage(){
   restoreGeneration++;
   watcher.track(null);currentJob=null;lastChoice=null;activeRequest=false;open=false;
   if(menu)menu.hidden=true;if(notice)notice.textContent="";renderStatus();
 }
 function updateVisibility(){
   if(!host||!host.isConnected)mount();
   if(location.href!==lastURL||preview&&(!feed()||!moved&&(!preview.area.isConnected||preview.link.href!==preview.url))){
    if(preview&&open)setOpen(false);
    preview=drag=null;host.classList.remove("dragging");
   }
   host.classList.toggle("preview",youtube);

   const p=feed()&&!preview?{found:false}:pick();
   if(location.href!==lastURL){lastURL=location.href;resetPage();restoreLatest()}
   const show=enabled&&!blocked.includes(location.hostname)&&(feed()?!!preview||open:p.found||!!currentJob||open);
   host.style.setProperty("display",show?"block":"none","important");
   if(show)place(p);
   else{open=false;menu.hidden=true}
 }
 function schedulePlace(){
  if(repositionPending)return;repositionPending=true;
  requestAnimationFrame(()=>{repositionPending=false;updateVisibility()});
 }
 function setOpen(value){
  open=value;menu.hidden=!open;trigger.setAttribute("aria-expanded",String(open));
  if(!open){clearMenus();}else if(currentJob)watcher.request();else if(!activeRequest)restoreLatest();
  schedulePlace();
 }
 function clearMenus(){if(root)root.querySelectorAll(".branch[data-open]").forEach(n=>n.removeAttribute("data-open"))}
 function flash(text,ok){
  notice.textContent=text;notice.className=ok?"ok":"error";
  statusBox.hidden=false;
 }
 function renderStatus(){
  if(!trigger||!bar)return;
  host.classList.toggle("has-job",!!currentJob&&busy(currentJob));
  controls(currentJob);
  if(!currentJob){
    repeat.hidden=true;root.querySelector(".job-state").textContent="";root.querySelector(".job-speed").textContent="";bar.style.width="0%";
    trigger.querySelector(".state").textContent=activeRequest?"Açılıyor…":"İndir";
    trigger.querySelector(".tiny-bar").style.width="0%";statusBox.hidden=!notice?.textContent;
    return;
  }
  let progress=Math.max(0,Math.min(100,Number(currentJob.progress)||0)),pct=currentJob.indeterminate?"…":Math.floor(progress)+"%";
  const text=currentJob.status==="Duraklatıldı"?"Ⅱ "+pct:currentJob.status==="Tamamlandı"?"✓ 100%":currentJob.status==="Hata"?"Hata":currentJob.status==="Kuyrukta"?"Sırada · "+pct:currentJob.status==="Dönüştürülüyor"?"İşleniyor · "+pct:pct;
  trigger.querySelector(".state").textContent=text;trigger.querySelector(".tiny-bar").style.width=progress+"%";
  statusBox.hidden=false;bar.style.width=progress+"%";root.querySelector(".job-state").textContent=NovaLang.t(currentJob.status)+" · "+pct;
  root.querySelector(".job-speed").textContent=speed(currentJob.speed)||"";
  repeat.hidden=currentJob.status!=="Tamamlandı"||!lastChoice;
  root.querySelector(".open-app").hidden=false;
 }
 function track(j){watcher.track(j)}
 async function restoreLatest(){
  const g=++restoreGeneration;
  try{const r=await message({type:"latest-job",page:location.href});if(g===restoreGeneration&&r?.job)track(r.job)}catch{}
 }
 function leaf(title,choice){
  let b=document.createElement("button");b.type="button";b.className="item";b.textContent=title;
  b.addEventListener("click",e=>{if(!e.isTrusted)return;e.stopPropagation();start(choice)});
  return b;
 }
 function branch(title,items){
  let box=document.createElement("div");box.className="branch";
  let b=document.createElement("button");b.type="button";b.className="item sub-trigger";b.textContent=title;
  let arrow=document.createElement("span");arrow.className="arrow";arrow.textContent="›";b.appendChild(arrow);
  let sub=document.createElement("div");sub.className="submenu";sub.append(...items);
  function activate(){for(const sibling of box.parentNode.children)if(sibling!==box&&sibling.classList?.contains("branch")){sibling.removeAttribute("data-open");sibling.querySelectorAll(".branch[data-open]").forEach(x=>x.removeAttribute("data-open"))}box.setAttribute("data-open","true")}
  b.addEventListener("pointerenter",activate);
  b.addEventListener("focus",activate);
  b.addEventListener("click",e=>{if(e.isTrusted){e.stopPropagation();activate()}});
  box.append(b,sub);return box;
 }
 async function start(choice,force=false){
  if(activeRequest)return;
  if(busy(currentJob)&&!force){flash("Bu indirme devam ediyor.",true);return}
  const p=pick();if(!p.url){flash("Medya bağlantısı bulunamadı.",false);return}
  const g=++restoreGeneration;lastChoice=choice;currentJob=null;activeRequest=true;clearMenus();
  watcher.track(null);
  flash("NovaDM açılıyor ve bağlantı kuruluyor…",true);
  renderStatus();
  try{
   let r=await message({type:"enqueue",page:location.href,job:{kind:"media",url:p.url,...choice,force}});
   if(g!==restoreGeneration)return;
   if(!r?.ok){if(r?.canOpen)root.querySelector(".open-app").hidden=false;throw Error(r?.error||"İşlem başarısız.")}
   flash(r.duplicate?"Mevcut indirme gösteriliyor.":"İndirme başlatılıyor…",true);track(r);
  }catch(e){if(g===restoreGeneration)flash(e.message,false)}
  finally{if(g===restoreGeneration){activeRequest=false;renderStatus()}}
 }
 function mount(){
  if(!document.documentElement)return;
  host=document.createElement("div");host.setAttribute("data-novadm","integration");
  host.style.cssText="all:initial!important;position:fixed!important;z-index:2147483646!important;display:none!important";
  root=host.attachShadow({mode:"closed"});
  root.innerHTML=`<style>
   :host{all:initial}*{box-sizing:border-box;font-family:Segoe UI,Arial,sans-serif}
   [hidden]{display:none!important}button{font:inherit;cursor:pointer;color:inherit}button:focus-visible,a:focus-visible{outline:2px solid #65e4bc;outline-offset:-2px}
   .tab{position:relative;display:flex;align-items:center;gap:7px;background:#172632;color:#ecf7f5;border:1px solid #57776f;border-radius:7px 7px 7px 7px;padding:5px 9px 6px;box-shadow:0 2px 12px #0006;font-size:11px;font-weight:650;white-space:nowrap;overflow:hidden;min-height:32px}
   .mark{width:24px;height:24px;display:block;flex:none}.stem{color:#8aeabe}.state{font-variant-numeric:tabular-nums;color:#a0e8cf}
   :host(.preview) .tab{position:absolute;top:0;left:0;right:auto;direction:ltr;flex-direction:row;cursor:grab;box-sizing:border-box;width:max-content;max-width:40px;height:40px;border-radius:20px;padding:0 5px;gap:5px;touch-action:none;user-select:none;transition:max-width .16s ease}
   :host(.preview.expand-left) .tab{right:0;left:auto;flex-direction:row-reverse}
   :host(.preview) .mark{width:28px;height:28px}
   :host(.preview) .tab:is(:hover,:focus-visible,[aria-expanded=true]),:host(.preview.has-job) .tab{max-width:min(var(--space),var(--fit))}
   :host(.dragging) .tab{cursor:grabbing;transition:none}
   .preview-label,:host(.preview) .tab>.brand,:host(.preview) .tab>.state{display:none}
   :host(.preview) .preview-label{display:block;font-size:12px;flex:none;padding-inline-end:6px}
   :host(.preview.expand-left) .preview-label{padding-inline-end:0;padding-inline-start:6px}
   :host(.preview.has-job) .tab:not(:hover):not(:focus-visible)[aria-expanded=false] .preview-label{position:absolute;visibility:hidden;width:max-content}
   :host(.preview.has-job) .tab:not(:hover):not(:focus-visible)[aria-expanded=false] .state{display:block;flex:none;padding:0 4px}
   :host(.preview.compact) .menu{left:clamp(calc(4px - var(--px)),0px,calc(100vw - var(--px) - 232px));right:auto}
   @media(prefers-reduced-motion:reduce){:host(.preview) .tab{transition:none}}
   .tiny-bar{position:absolute;bottom:0;left:0;height:2px;background:#65e4bc;width:0%}.tab:hover{background:#213c40}
   .menu,.submenu{position:absolute;background:#19252b;color:#e8f0f2;border:1px solid #3b5053;border-radius:8px;padding:5px;box-shadow:0 9px 22px #0008;min-width:180px;z-index:1}
   .menu{top:calc(100% + 4px);left:0;width:214px}.menu-title{font-size:10px;color:#9db0b6;font-weight:700;padding:7px 9px 5px;text-transform:uppercase;letter-spacing:.4px}
   .item{width:100%;display:flex;align-items:center;justify-content:space-between;text-align:left;background:transparent;border:0;border-radius:4px;padding:9px;color:#e9f1f2;font-size:12px;white-space:nowrap;min-height:32px}
   .item:hover,.item:focus,.branch[data-open]>.item{background:#304247;outline:none}.arrow{color:#9fb6b8;font-size:17px;line-height:12px}
   .branch{position:relative}.submenu{display:none;left:100%;top:-4px;margin-left:0;width:max-content;min-width:178px}.branch[data-open]>.submenu{display:block}
   :host(.left) .menu{left:auto;right:0}:host(.left) .submenu{left:auto;right:100%}:host(.left) .arrow{transform:rotate(180deg)}
   :host(.above) .menu{top:auto;bottom:calc(100% + 4px)}:host(.above) .submenu{top:auto;bottom:0}
   :host(.compact) .menu{left:auto;right:0;max-height:65vh;overflow:auto}:host(.compact) .submenu{position:static;margin:2px 0 3px 5px;border:0;box-shadow:none;background:#24353a;min-width:0;width:auto}
   .status{margin-top:4px;border-top:1px solid #3b5053;padding:8px;font-size:11px;color:#a9c5c3}.status-line{display:flex;justify-content:space-between;gap:5px;font-variant-numeric:tabular-nums}
   .meter{height:4px;border-radius:5px;background:#34474a;margin:7px 0;overflow:hidden}.meter i{background:#65e4bc;height:100%;width:0;display:block}
   .ok,.error{font-size:11px;line-height:1.4;overflow-wrap:anywhere;margin:5px 0}.ok{color:#a5efd4}.error{color:#ffb4a9}
   .minor{display:block;border:0;background:transparent;color:#9fdcc7;font-size:11px;padding:6px 0;text-decoration:none;text-align:left;cursor:pointer}
.job-controls{display:flex;flex-wrap:wrap;gap:5px;margin:8px 0}.job-controls[hidden],.job-controls button[hidden]{display:none!important}.job-controls button{flex:1 1 auto;width:auto;min-height:31px;background:#263e44;color:#eafffa;border:1px solid #456369;border-radius:6px;font-size:12px;font-weight:600;cursor:pointer;padding:6px}.job-controls button:hover{background:#35555b}.job-controls [data-control=resume]{background:#65e4bc;color:#102723}.job-controls button:disabled{opacity:.6}
   </style>
   <button class="tab" type="button" aria-expanded="false" aria-label="NovaDM indirme menüsü"><svg xmlns="http://www.w3.org/2000/svg" class="mark" width="24" height="24" aria-hidden="true" focusable="false" viewBox="0 0 256 256">
<defs>
<linearGradient id="base" x1="0" y1="0" x2=".6" y2="1"><stop stop-color="#153d40"/><stop offset="1" stop-color="#081922"/></linearGradient>
<linearGradient id="mint" gradientUnits="userSpaceOnUse" x1="90" y1="44" x2="171" y2="211"><stop stop-color="#7dffda"/><stop offset="1" stop-color="#14bb9c"/></linearGradient>
<linearGradient id="ice" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#baffeb"/><stop offset="1" stop-color="#ffffff"/></linearGradient>
</defs>
<rect x="2" y="2" width="252" height="252" rx="59" fill="url(#base)" stroke="#235357" stroke-width="2"/>

<path d="M48 204V68Q48 48 68 48H83V187Q83 204 66 204ZM163 69Q163 48 184 48H199V162Q196 156 189 147L163 116Z" fill="url(#mint)"/>
<path d="M48 91V70Q48 48 69 48H80Q92 48 101 60L170 148V195L78 85Q60 65 48 91Z" fill="#0b232b"/>
<path d="M48 85V69Q48 48 69 48H81Q92 48 102 60L182 151Q195 166 195 180H222L179 224L136 180H161Q160 174 151 165L80 86Q60 62 48 85Z" fill="url(#ice)"/>
</svg><span class="preview-label" data-no-l10n></span><span class="brand">Nova<span class="stem">DM</span></span><span class="state">İndir</span><i class="tiny-bar"></i></button>
   <div class="menu" hidden><div class="menu-title">İndirme seçenekleri</div><div class="choices"></div><div class="status" hidden>
   <div class="status-line"><span class="job-state"></span><span class="job-speed"></span></div><div class="meter"><i></i></div><div class="ok" id="notice" role="status"></div>
   <div class="job-controls" hidden></div><button class="minor repeat" type="button" hidden>Tekrar indir</button><a class="minor open-app" href="novadm://open" hidden>NovaDM uygulamasını aç</a></div></div>`;
  trigger=root.querySelector(".tab");menu=root.querySelector(".menu");statusBox=root.querySelector(".status");notice=root.querySelector("#notice");bar=root.querySelector(".meter i");repeat=root.querySelector(".repeat");
  controls=Nova.jobControls(root.querySelector(".job-controls"),watcher);
  const video=branch("Video · MP4",VIDEO.map(([q,label])=>leaf(label,{mode:"video",quality:q,audio_format:"mp3"})));
  const audio=branch("Ses",AUDIO.map(([fmt,label])=>sourceFormats.has(fmt)?leaf(label,{mode:"audio",audio_format:fmt,quality:"source"}):branch(label,BITRATES.map(([q,name])=>leaf(name,{mode:"audio",audio_format:fmt,quality:q})))));
  root.querySelector(".choices").append(video,audio);NovaLang.watch(root);
  const lang=(api.i18n?.getUILanguage?.()||navigator.language).split("-")[0];
  trigger.querySelector(".preview-label").textContent=({tr:"NovaDM ile indir",de:"Mit NovaDM laden",fr:"Télécharger via NovaDM",es:"Descargar con NovaDM",it:"Scarica con NovaDM",ru:"Скачать с NovaDM"})[lang]||"Download with NovaDM";
  if(youtube)bindDrag();
  trigger.addEventListener("click",e=>{
   if(skipClick&&e.detail){skipClick=false;e.preventDefault();e.stopPropagation();return}
   if(e.isTrusted)setOpen(!open)
  });
  repeat.addEventListener("click",e=>{if(e.isTrusted&&lastChoice&&!busy(currentJob))start(lastChoice,true)});
  root.addEventListener("keydown",e=>{if(e.key==="Escape"){setOpen(false);trigger.focus()}});
  document.documentElement.appendChild(host);
  renderStatus();
 }
 async function prefs(){try{let s=await message({type:"overlay-settings"});if(s?.ok){enabled=s.overlay;blocked=s.blockedHosts||[]}}catch{}updateVisibility()}
 api.runtime.onMessage.addListener((req,sender,respond)=>{
  if(req.type==="session-file"){
    if(sender.url!==api.runtime.getURL("popup.html")||sender.tab||!req.consent||req.url!==pick().direct){
      respond({ok:false});return false;
    }
    Nova.sessionFile(req.url,req.consent).then(ok=>respond({ok}));return true;
  }
  if(req.type==="media-source"){const {element,...p}=pick();respond({ok:true,...p});return false}
  if(req.type==="job-started"){restoreGeneration++;activeRequest=false;if(!host||!host.isConnected)mount();track(req.job);updateVisibility();return false}
  if(req.type==="notice"){if(!host||!host.isConnected)mount();setOpen(true);flash(req.text,!!req.ok);return false}
  return false;
 });
 if(api.storage?.onChanged)api.storage.onChanged.addListener((changes,area)=>{if(area==="local"&&(changes.overlay||changes.blockedHosts))prefs()});
 document.addEventListener("pointerdown",e=>{if(open&&host&&!e.composedPath().includes(host))setOpen(false)},true);
 window.addEventListener("scroll",schedulePlace,true);window.addEventListener("resize",schedulePlace);document.addEventListener("fullscreenchange",schedulePlace);
 prefs().then(restoreLatest);setInterval(updateVisibility,1200);
})();
