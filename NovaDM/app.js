"use strict";
const sessionMeta=document.querySelector('meta[name="nova-session"]');
const token=sessionMeta?.content||sessionStorage.getItem("nova-session")||"", el=id=>document.getElementById(id);
if(sessionMeta){
 sessionMeta.remove();
 history.replaceState(null,"","/");
 sessionStorage.setItem("nova-session",token);
}
let state={jobs:[],settings:{},tools:{},core:{}}, filter="all",kind="file",toastTimer;
// The amount is a suggestion. Checkout happens on the external profile.
const coffeeProfile="adrenalinetr";
function showCoffee(profile,link){
 if(!/^[a-zA-Z0-9_-]{1,60}$/.test(profile))return;
 link.href="https://buymeacoffee.com/"+profile;
 link.hidden=false;
}
showCoffee(coffeeProfile,el("coffee"));
const labels={all:"Tüm indirmeler",active:"Devam eden",queued:"Kuyruk",done:"Tamamlanan"};
NovaLang.watch(document.body);
const active=j=>["İndiriliyor","Dönüştürülüyor","Durduruluyor"].includes(j.status);
const queued=j=>["Kuyrukta","Duraklatıldı","Hata"].includes(j.status);
const done=j=>j.status==="Tamamlandı";
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const bytes=v=>{if(!v)return "0 B";let i=Math.min(4,Math.floor(Math.log(v)/Math.log(1024)));return (v/1024**i).toFixed(i?1:0)+" "+["B","KB","MB","GB","TB"][i]};
async function api(path,data){let res=await fetch("/api/"+path,{method:data===undefined?"GET":"POST",headers:{"X-Nova-Token":token,"Content-Type":"application/json"},body:data===undefined?undefined:JSON.stringify(data)});let out=await res.json();if(!res.ok)throw Error(out.error||"İşlem başarısız.");return out}
function toast(msg){el("toast").textContent=msg;el("toast").classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(()=>el("toast").classList.remove("show"),3200)}
async function refresh(){try{state=await api("state");NovaLang.use(state.settings.language,state.systemLanguage);render()}catch(e){if(el("folder"))el("folder").textContent="Yerel bağlantı kesildi."}}
function searchKey(value){return value.normalize("NFC").replace(/[İIı]/g,"i").toLowerCase()}
const jobRows=new Map();
function render(){el("setup-status").textContent=state.core.ready?"Güncelleme hazır · Modüller → Kur":(state.tools.status||"").slice(0,80);const all=state.jobs;el("count-all").textContent=all.length;el("count-active").textContent=all.filter(active).length;el("count-queued").textContent=all.filter(queued).length;el("count-done").textContent=all.filter(done).length;el("speed").textContent=bytes(all.reduce((n,j)=>n+(active(j)?j.speed||0:0),0))+"/s";el("active").textContent=all.filter(active).length;el("done").textContent=all.filter(done).length;el("folder").textContent=state.settings.folder||"";el("version").textContent="Sürüm "+state.version;
let query=searchKey(el("search").value);let jobs=all.filter(j=>(filter==="all"||filter==="active"&&active(j)||filter==="queued"&&queued(j)||filter==="done"&&done(j))&&(searchKey(j.name+" "+j.url+" "+j.source).includes(query)));el("empty").hidden=jobs.length!==0;const list=el("jobs"), live=new Set(jobs.map(j=>j.id));
for(const [id,row] of jobRows)if(!live.has(id)){row.remove();jobRows.delete(id)}
let cursor=list.firstElementChild;
for(const j of jobs){
 let row=jobRows.get(j.id);
 const key=JSON.stringify([j.name,j.kind,j.url,j.source,j.status,j.output,state.settings.language,state.systemLanguage]);
 if(!row||key!==row.renderKey){
   const template=document.createElement("template");
   template.innerHTML=jobHTML(j);
   const fresh=template.content.firstElementChild;
   if(row){
     const buttons=row.querySelector(".ops");
     if(row.actionKey===actionKey(j))fresh.querySelector(".ops").replaceWith(buttons);
     if(row===cursor)cursor=fresh;
     row.replaceWith(fresh);
   }
   row=fresh;row.renderKey=key;row.actionKey=actionKey(j);jobRows.set(j.id,row);
 }
 if(row!==cursor)list.insertBefore(row,cursor);
 cursor=row.nextElementSibling;
 if(row.lastMessage!==j.message){
   const detail=row.querySelector(".file-detail .sub");
   detail.textContent=detail.title=j.message?NovaLang.t(j.message):j.url||j.source||"";
   row.lastMessage=j.message;
 }
 const progressKey=[j.progress,j.indeterminate,j.status,j.speed,j.size].join("|");
 if(row.progressKey!==progressKey){
   const pct=Math.min(done(j)?100:99.9,Math.max(0,Number(j.progress)||0));
   const meter=row.querySelector(".meter");
   meter.previousElementSibling.textContent=j.indeterminate&&active(j)?"—":Math.floor(pct)+"%";
   meter.firstElementChild.style.width=pct+"%";
   meter.nextElementSibling.textContent=j.speed?bytes(j.speed)+"/s":"";
   row.querySelector(".size").textContent=j.size?bytes(j.size):"—";
   row.progressKey=progressKey;
 }
}
function actionKey(j){return JSON.stringify([j.kind,j.status,!!j.output])}
function jobHTML(j){let progress=Math.max(0,Math.min(100,Number(j.progress)||0));let type=j.kind==="file"?(j.name.split(".").pop().slice(0,5)||"FILE"):j.kind==="media"?"AV":j.kind==="rename"?"EXT":"FX";let statusClass=done(j)?"green":j.status==="Hata"?"red":queued(j)?"amber":active(j)?"green":"";let buttons=(active(j)||j.status==="Kuyrukta")?'<button data-a="pause" title="Duraklat">Ⅱ</button>':(j.status==="Duraklatıldı"||j.status==="Hata")?'<button data-a="resume" title="Tekrar başlat">▷</button>':"";if(!active(j))buttons+='<button data-a="open" title="Klasörü aç">↗</button><button data-a="remove" title="Listeden kaldır">×</button>';if(done(j)&&j.output&&j.kind!=="media")buttons='<button data-a="convert" title="Dosyayı dönüştür">⇄</button>'+buttons;
return '<article class="job" data-id="'+esc(j.id)+'"><div class="fname"><div class="file-icon">'+esc(type)+'</div><div class="file-detail"><span class="name" title="'+esc(j.name)+'">'+esc(j.name)+'</span><div class="sub" title="'+esc((j.message?NovaLang.t(j.message):j.url||j.source))+'">'+esc((j.message?NovaLang.t(j.message):j.url||j.source))+'</div></div></div><div><span class="status '+statusClass+'">'+esc(j.status)+'</span></div><div><span>'+progress.toFixed(0)+'%</span><div class="meter"><i style="width:'+progress+'%"></i></div><div class="sub">'+(j.speed?bytes(j.speed)+"/s":"")+'</div></div><span class="size">'+(j.size?bytes(j.size):"—")+'</span><div class="ops">'+buttons+'</div></article>'}
if(kind==="tools"&&el("dialog").open){for(let t of ["yt-dlp","ffmpeg","deno"]){let n=el("tool-"+t);if(n)n.textContent=state.tools[t]?"Kurulu":"Kurulu değil"}let s=el("tool-status");if(s)s.textContent=state.tools.status||"";let c=el("core-status");if(c)c.textContent=state.core.status||"Henüz kontrol edilmedi.";let i=el("core-install");if(i)i.disabled=!state.core.ready}
}
function field(label,id,type="text",value="",placeholder=""){return '<div class="field"><label for="'+id+'">'+label+'</label><input id="'+id+'" name="'+id+'" type="'+type+'" value="'+esc(value)+'" placeholder="'+esc(placeholder)+'"></div>'}
const videoSizes=[["2160","4K (2160p)"],["1440","2K (1440p)"],["1080","1080p Full HD"],["720","720p"],["480","480p"],["360","360p"],["240","240p"],["144","144p"]];
function choose(label,id,options,selected){return '<div class="field"><label for="'+id+'">'+label+'</label><select id="'+id+'" name="'+id+'">'+options.map(([v,t])=>'<option value="'+esc(v)+'" '+(v===selected?"selected":"")+'>'+esc(t)+'</option>').join("")+'</select></div>'}
function bindPaths(){
 for(const [id,target] of [['source','source'],['folder-input','folder']]){
  const input=el(id);if(!input)continue;
  const row=document.createElement('div');row.className='path-actions';input.after(row);
  const inline=document.createElement('div');inline.className='path-line';
  input.before(inline);inline.append(input);
  async function select(mode){
    if(row.inert)return;
    row.inert=true;inline.inert=true;inline.setAttribute('aria-busy','true');
    try{
      const initial=target==="folder"&&mode==="browse"?input.value:"";
      let r=await api("pick",{target,mode,initial});
      if(input.isConnected&&r.path)input.value=r.path;
    }catch(e){if(input.isConnected)el("dialog-error").textContent=e.message}
    finally{row.inert=false;inline.inert=false;inline.removeAttribute('aria-busy')}
  }
  for(const [mode,label] of [['browse','Gözat'],['drop','Sürükle ve bırak']]){
    const b=document.createElement('button');b.type='button';b.className='secondary';
    if(mode==='browse')b.dataset.pick=target;
    b.textContent=NovaLang.t(label);b.onclick=()=>select(mode);(mode==='browse'?inline:row).append(b);
  }
  input.ondragover=e=>e.preventDefault();
  input.ondrop=e=>{
    e.preventDefault();
    const path=e.dataTransfer.getData('text/plain').trim().replace(/^"|"$/g,'');
    if(/^[A-Za-z]:[\\/][^\r\n]*$/.test(path)){input.value=path;return}
    if(e.dataTransfer.files.length)select('drop');
  };
 }
}
function folder(){return field("Kayıt klasörü","folder-input","text",state.settings.folder||"")}
function showDialog(type,source=""){kind=type;el("dialog-error").textContent="";el("submit").hidden=type==="tools"||type==="browser";el("submit").textContent=type==="settings"?"Kaydet":"Başlat";let h="",content="";
if(type==="file"){h="Yeni indirme";content=field("Dosya bağlantısı","url","url","","https://…")+folder()+'<p class="note">Sunucu destekliyorsa dosya otomatik olarak birden fazla parçaya bölünür ve kaldığı yerden devam eder.</p>'}
if(type==="media"){h="Video ve ses indir";content=field("Video veya oynatma listesi bağlantısı","url","url","","https://…")+choose("İndirme türü","mode",[["video","Video (MP4)"],["audio","Yalnızca ses"]],"video")+'<div id="media-options"></div><label class="check"><input id="playlist" type="checkbox">Oynatma listesini dahil et</label>'+folder()+'<p class="note">Yalnızca indirmeye yetkili olduğun içerikleri kullan. yt-dlp ve FFmpeg modülleri gerekir. YouTube için Deno da önerilir.</p>'}
if(type==="convert"){h="Dosya dönüştür";content=field("Kaynak dosyanın tam yolu","source","text",source,"C:\\Users\\…")+choose("İşlem türü","convert-mode",[["convert","Gerçek format dönüşümü"],["rename","Uzantıyı değiştir (kopyala)"]],"convert")+'<div id="convert-options"></div>'+folder()+'<p class="note">Kaynak dosya korunur. Uzantıyı değiştirmek dosya biçimini değiştirmez.</p>'}
if(type==="settings"){h="Ayarlar";content=choose("Dil","language",[["auto","Otomatik"],...NovaLang.codes.map((v,i)=>[v,NovaLang.labels[i]])],state.settings.language||"auto")+folder()+'<div class="two">'+field("Parça sayısı (1–16)","parallel","number",state.settings.parallel)+field("Eş zamanlı işlem (1–8)","queue","number",state.settings.queue)+'</div>'+field("İşlem başına hız sınırı (KB/s, 0 = sınırsız)","speed-limit","number",state.settings.speed)+'<label class="check"><input id="auto-update" type="checkbox" '+(state.settings.auto_update?'checked':'')+'>yt-dlp güncellemelerini günlük kontrol et</label><label class="check"><input id="auto-core" type="checkbox" '+(state.settings.auto_core?'checked':'')+'>Ana sürüm güncellemelerini günlük kontrol et</label>'+'<p class="note">Güncelleme kaynağı · AdrenalineTR/NovaDM<br>Yeni paket otomatik indirilir. Kurulum için Modüller bölümünden Kur seçeneğini kullan.</p>'}
if(type==="browser"){h="Tarayıcı uzantıları";content='<p class="note">Chrome, Firefox, Opera ve Yandex için uzantıyı kurduktan sonra bu kodla NovaDM’ye bağlan.</p><div class="field"><label for="pair-code">Eşleştirme kodu</label><input id="pair-code" readonly value="Yükleniyor…"></div><div class="dialog-actions"><button type="button" class="secondary" id="copy-pair">Kodu kopyala</button><button type="button" class="secondary" id="reset-pair">Kodu yenile</button></div><p class="note">Yeni EXE paketiyle tarayıcı bağlantısı otomatik kaydedilir. Tarayıcıdan indir komutu uygulamayı açabilir. Gerekirse kodu uzantıya bir kez gir. Kod yenilenirse önceki eşleştirmeler iptal olur.</p><div class="tool-card"><div><strong>Chrome · Opera · Yandex</strong><small>chromium / NovaDM-yandex.crx</small></div></div><div class="tool-card"><div><strong>Firefox</strong><small>firefox / manifest.json</small></div></div>'}
if(type==="tools"){h="İsteğe bağlı modüller";content='<div class="tool-card"><div><strong>yt-dlp</strong><small id="tool-yt-dlp"></small></div><button type="button" class="secondary" data-tool="yt-dlp">Kur / yenile</button></div><div class="tool-card"><div><strong>FFmpeg &amp; FFprobe</strong><small id="tool-ffmpeg"></small></div><button type="button" class="secondary" data-tool="ffmpeg">Kur / yenile</button></div><div class="tool-card"><div><strong>Deno</strong><small id="tool-deno"></small></div><button type="button" class="secondary" data-tool="deno">Kur / yenile</button></div><button type="button" class="secondary" data-tool="update">yt-dlp güncelle</button><div class="tool-status" id="tool-status"></div><div class="tool-card"><div><strong>NovaDM</strong><small id="core-status"></small></div><button type="button" class="secondary" id="core-check">Kontrol et</button><button type="button" class="secondary" id="core-install" disabled>Kur</button></div><p class="note">Modüller Windows x64 için resmi dağıtım kanallarından indirilir ve SHA-256 özeti kontrol edilir. FFmpeg dönüşüm ve medya birleştirme için gereklidir.</p>'}
el("dialog-title").textContent=h;el("dialog-content").innerHTML=content;bindPaths();if(type==="media"){let audioOpts=[["original","Original (yeniden kodlama yok)"],["mp3","MP3"],["aac","AAC"],["m4a","M4A (AAC)"],["opus","Opus"],["wav","WAV (PCM)"],["flac","FLAC"],["alac","ALAC"]];let bitrate=()=>{let fmt=el("audio-format").value;el("bitrate-options").innerHTML=["original","wav","flac","alac"].includes(fmt)?'<p class="note">Kaynak kalite korunur. Kayıplı kaynak, kayıpsız formata çevrilse bile daha kaliteli olmaz.</p>':choose("Ses bit hızı / hedef","quality",[["320","320 kbps"],["256","256 kbps"],["192","192 kbps"],["128","128 kbps"],["96","96 kbps"]],"320")};let draw=()=>{let audio=el("mode").value==="audio";el("media-options").innerHTML=audio?choose("Ses biçimi","audio-format",audioOpts,"original")+'<div id="bitrate-options"></div>':choose("Video çözünürlüğü (en fazla)","quality",videoSizes,"1080");if(audio){el("audio-format").onchange=bitrate;bitrate()}};el("mode").onchange=draw;draw()}
if(type==="convert"){let draw=()=>{el("convert-options").innerHTML=el("convert-mode").value==="rename"?field("Yeni uzantı","ext","text","","txt"):choose("Hedef biçim","ext",["mp3","wav","flac","aac","m4a","ogg","mp4","mkv","webm","mov","avi","gif","png","jpg","webp"].map(x=>[x,x.toUpperCase()]),"mp3")+'<div id="convert-size"></div>';
 if(el("convert-mode").value==="rename")return;
 el("ext").onchange=()=>{
   const sizes=el("convert-size");
   const prev=el("quality")?.value||"source";
   sizes.innerHTML=["mp4","mkv","webm","mov","avi"].includes(el("ext").value)
     ?choose("Video çözünürlüğü (en fazla)","quality",[["source","Kaynak çözünürlüğünü koru"],...videoSizes],prev):"";
 };
 el("ext").onchange();
};el("convert-mode").onchange=draw;draw()}
if(type==="file")el("url").autofocus=true;
el("dialog").showModal();if(type==="browser"){
    api("browser-pair").then(d=>{if(el("pair-code"))el("pair-code").value=d.code}).catch(e=>{if(el("dialog-error"))el("dialog-error").textContent=e.message});
    el("copy-pair").onclick=async()=>{let input=el("pair-code");input.select();try{await navigator.clipboard.writeText(input.value);toast("Eşleştirme kodu kopyalandı.")}catch(e){try{document.execCommand("copy");toast("Eşleştirme kodu kopyalandı.")}catch(e){toast("Ctrl+C ile kodu kopyala.")}}};
    el("reset-pair").onclick=async()=>{if(!confirm(NovaLang.t("Tüm eski eşleştirmeler iptal edilsin mi?")))return;try{let d=await api("browser-reset",{});el("pair-code").value=d.code;toast("Yeni kod oluşturuldu.")}catch(e){el("dialog-error").textContent=e.message}};
}if(type==="tools"){el("core-check").onclick=async()=>{try{await api("core-check",{});toast("Sürüm kontrolü başlatıldı.")}catch(e){toast(e.message)}};el("core-install").onclick=async()=>{if(confirm(NovaLang.t("NovaDM kapatılsın ve güncelleme sihirbazı açılsın mı?")))try{await api("core-install",{});el("dialog").close();toast("Güncelleme kuruluyor.")}catch(e){toast(e.message)}}}render()}
document.addEventListener("click",async e=>{let b=e.target.closest("button");if(!b)return;if(b.dataset.dialog){showDialog(b.dataset.dialog);return}if(b.dataset.filter){filter=b.dataset.filter;document.querySelectorAll(".nav[data-filter]").forEach(n=>n.classList.toggle("active",n.dataset.filter===filter));el("heading").textContent=labels[filter];render();return}if(b.dataset.tool){try{await api("tools",{action:b.dataset.tool});toast("Araç işlemi başlatıldı.");await refresh()}catch(e){el("dialog-error").textContent=e.message}return}if(b.dataset.a){let id=b.closest(".job").dataset.id,action=b.dataset.a,j=state.jobs.find(j=>j.id===id);if(action==="convert"){showDialog("convert",j.output);return}if(action==="remove"&&!confirm(NovaLang.t("İşi listeden kaldır? Tamamlanan dosyalar silinmez.")))return;try{await api("action",{id,action});await refresh()}catch(e){toast(e.message)}}});
el("close").onclick=el("cancel").onclick=()=>el("dialog").close();
el("form").onsubmit=async e=>{e.preventDefault();let v=id=>el(id)?.value,check=id=>!!el(id)?.checked;try{el("submit").disabled=true;el("dialog-error").textContent="";if(kind==="settings"){await api("settings",{language:v("language"),folder:v("folder-input"),parallel:+v("parallel"),queue:+v("queue"),speed:+v("speed-limit"),auto_update:check("auto-update"),auto_core:check("auto-core")});NovaLang.use(v("language"),state.systemLanguage);toast("Ayarlar kaydedildi.")}else if(kind!=="tools"){await api("add",{kind:kind==="convert"?v("convert-mode"):kind,folder:v("folder-input"),url:v("url"),source:v("source"),ext:v("ext"),mode:v("mode"),quality:v("quality"),audio_format:v("audio-format"),playlist:check("playlist")});toast("Kuyruğa eklendi.")}el("dialog").close();await refresh()}catch(e){el("dialog-error").textContent=e.message}finally{el("submit").disabled=false}};
el("search").oninput=render;
el("pause-all").onclick=async()=>{for(let j of state.jobs.filter(j=>active(j)||j.status==="Kuyrukta"))try{await api("action",{id:j.id,action:"pause"})}catch(e){toast(e.message)}await refresh()};
el("resume-all").onclick=async()=>{for(let j of state.jobs.filter(j=>j.status==="Duraklatıldı"))try{await api("action",{id:j.id,action:"resume"})}catch(e){toast(e.message)}await refresh()};
el("quit").onclick=async()=>{if(confirm(NovaLang.t("NovaDM kapatılsın mı? Etkin işlemler duraklatılır."))){await api("quit",{});document.title=NovaLang.t("NovaDM kapatıldı");document.body.innerHTML="<main><h1>NovaDM kapatıldı</h1><p>Bu pencereyi kapatabilirsin.</p></main>"}};
// The engine remains available while its notification icon is active.
let windowSession=null;
async function attachWindow(){
 if(windowSession)return;
 const session=windowSession=new AbortController();
 try{
  const res=await fetch("/api/window",{headers:{"X-Nova-Token":token},signal:session.signal,cache:"no-store"});
  if(!res.ok)return;
  const reader=res.body.getReader();
  while(!(await reader.read()).done){}
 }catch(_){}
 if(windowSession===session){
  windowSession=null;
  setTimeout(attachWindow,350);
 }
}
addEventListener("pagehide",()=>{windowSession?.abort();windowSession=null});
addEventListener("pageshow",attachWindow);
attachWindow();
refresh();setInterval(refresh,1000);
