"use strict";
(() => {
 const api=globalThis.chrome||globalThis.browser;
 const VIDEO=[["2160","4K (2160p)"],["1440","2K (1440p)"],["1080","1080p Full HD"],["720","720p HD"],["480","480p"],["360","360p"],["240","240p"],["144","144p"]];
 const AUDIO=[["original","Original · yeniden kodlama yok"],["mp3","MP3"],["aac","AAC"],["m4a","M4A (AAC)"],["opus","Opus"],["wav","WAV (PCM)"],["flac","FLAC"],["alac","ALAC"]];
 const BITRATES=[["320","320 kbps"],["256","256 kbps"],["192","192 kbps"],["128","128 kbps"],["96","96 kbps"]];
 const sourceFormats=new Set(["original","wav","flac","alac"]);
 const call=(fn,ctx,...args)=>new Promise((resolve,reject)=>{
   try { fn.call(ctx,...args,result=>{const err=api.runtime.lastError; if(err)reject(Error(err.message));else resolve(result)}); }
   catch(e){reject(e)}
 });
 const message=data=>call(api.runtime.sendMessage,api.runtime,data);
 const httpURL=u=>{try{let p=new URL(u);return /^https?:$/.test(p.protocol)&&!p.username&&!p.password?p.href:""}catch{return ""}};
 const hostOf=u=>{try{return new URL(u).hostname.toLowerCase()}catch{return ""}};
 const platform=u=>{let h=hostOf(u);return ["youtube.com","youtu.be","vimeo.com","dailymotion.com","soundcloud.com","twitch.tv","tiktok.com","bandcamp.com","facebook.com","instagram.com","x.com","twitter.com"].some(x=>h===x||h.endsWith("."+x))};
 const mediaPage=u=>{try{
   const p=new URL(u),h=p.hostname, path=p.pathname;
   if(h==="youtu.be")return path.length>1;
   if(/(^|\.)youtube\.com$/.test(h))return path==="/watch"||/^\/(shorts|live|embed)\//.test(path);
   if(/(^|\.)vimeo\.com$/.test(h))return /\/\d+/.test(path);
   if(/(^|\.)dailymotion\.com$/.test(h))return /\/video\//.test(path);
   if(/(^|\.)soundcloud\.com$/.test(h))return path.split("/").filter(Boolean).length>=2;
   if(/(^|\.)tiktok\.com$/.test(h))return /\/video\//.test(path);
   if(/(^|\.)bandcamp\.com$/.test(h))return /\/(track|album)\//.test(path);
   return false;
 }catch{return false}};
 const resolveMedia=(page,src)=>platform(page)?httpURL(page):httpURL(src)||httpURL(page);
 function options(select,list,selected){select.replaceChildren(...list.map(([value,title])=>{let o=document.createElement("option");o.value=value;o.textContent=title;o.selected=value===selected;return o}));}
 function bindQuality(mode,format,quality,formatBlock,qualityBlock,info){
  options(format,AUDIO,"original");
  function update(){
    const audio=mode.value==="audio", fmt=format.value;
    formatBlock.hidden=!audio; qualityBlock.hidden=audio&&sourceFormats.has(fmt);
    if(!audio)options(quality,VIDEO,"1080");else if(!sourceFormats.has(fmt))options(quality,BITRATES,"320");
    info.textContent=!audio?"Seçilen çözünürlük üst sınırdır.":fmt==="original"?"Kaynaktaki ses akışı yeniden kodlanmadan alınır.":sourceFormats.has(fmt)?"Kayıpsız çıktı; kaynak kalitesini yükseltmez.":"Bit hızı hedef değerdir; kaynak kalitesi artmaz.";
  }
  mode.addEventListener("change",update);format.addEventListener("change",update);update();
  return ()=>({mode:mode.value,quality:mode.value==="audio"&&sourceFormats.has(format.value)?"source":quality.value,audio_format:mode.value==="audio"?format.value:"mp3"});
 }
 // One request at a time. A desktop resume must be observed even after a long pause.
 const busy=j=>!!j&&["Kuyrukta","İndiriliyor","Dönüştürülüyor","Durduruluyor","Duraklatıldı"].includes(j.status);
 function watchJob(tabId,onChange,onError){
   let current=null,timer=0,generation=0,acting=false;
   function schedule(delay){
     clearTimeout(timer);
     if(busy(current))timer=setTimeout(()=>request(),delay);
   }
   function track(j){
     generation++;acting=false;current=j;
     if(j)onChange(j);
     schedule(j?.status==="Duraklatıldı"?1200:800);
   }
   async function request(action){
     if(!current||acting)return;
     clearTimeout(timer);
     const g=++generation;
     acting=!!action;
     try{
       const r=await message({type:action?"job-action":"job-status",action,id:current.id,tabId:tabId()});
       if(g!==generation)return;
       if(!r?.ok||r.id!==current.id)throw Error(r?.error||"NovaDM bağlantısı kesildi.");
       track(r);
     }catch(e){
       if(g!==generation)return;
       acting=false;onError(e.message);
       if(e.message!=="İndirme bulunamadı.")schedule(3000);
     }
   }
   return {track,request};
 }
 function jobControls(box,watcher){
   for(const [action,label] of [["pause","Duraklat"],["resume","▷ Devam ettir"],["open","Klasörü aç"]]){
     const button=document.createElement("button");
     button.type="button";button.dataset.control=action;button.textContent=NovaLang.t(label);
     button.addEventListener("click",async e=>{
       if(!e.isTrusted||button.disabled)return;
       e.stopPropagation();button.disabled=true;
       try{await watcher.request(action)}finally{button.disabled=false}
     });
     box.appendChild(button);
   }
   return j=>{
     box.hidden=!j;
     if(!j)return;
     box.querySelector('[data-control=pause]').hidden=!["İndiriliyor","Kuyrukta","Dönüştürülüyor"].includes(j.status);
     box.querySelector('[data-control=resume]').hidden=!["Duraklatıldı","Hata"].includes(j.status);
   };
 }
 // Use the browser's cookie jar in place. Never read cookies or forward them to NovaDM.
 function directSource(raw){
   if(!raw)return "";
   try{
     const u=new URL(raw,location.href);
     if(u.protocol!=="https:"||u.origin!==location.origin||u.username||u.password)return "";
     if(!/\.(mp4|m4v|mov|webm|mp3|m4a|ogg|opus|wav|flac|aac)$/i.test(u.pathname))return "";
     u.hash="";return u.href;
   }catch{return ""}
 }
 async function sessionFile(raw,consent){
   const url=directSource(raw);
   if(consent!==true||!url)return false;
   const max=256*1024*1024;
   try{
     const r=await fetch(url,{credentials:"same-origin",mode:"same-origin",referrerPolicy:"origin",redirect:"error",cache:"no-store"});
     const mime=(r.headers.get("content-type")||"").split(";")[0];
     if(r.status!==200||!r.body||!/^((audio|video)\/|application\/octet-stream$)/i.test(mime)||Number(r.headers.get("content-length"))>max){
       await r.body?.cancel();return false;
     }
     const reader=r.body.getReader(), parts=[];let size=0;
     for(;;){
        const {done,value}=await reader.read();if(done)break;
        size+=value.byteLength;
        if(size>max){await reader.cancel();return false}
        parts.push(value);
     }
     if(!size)return false;
     const a=document.createElement("a");
     const rawName=new URL(url).pathname.split("/").pop();
     let name;
     try{name=decodeURIComponent(rawName)}catch{name=rawName}
     a.download=name.replace(/[<>:"\/\\|?*\x00-\x1f]/g,"_");
     a.href=URL.createObjectURL(new Blob(parts,{type:"application/octet-stream"}));
     try{a.click()}finally{setTimeout(()=>URL.revokeObjectURL(a.href),30000)}
     return true;
   }catch{return false}
 }
 globalThis.Nova={sessionFile,directSource,busy,watchJob,jobControls,api,call,message,httpURL,hostOf,platform,mediaPage,resolveMedia,VIDEO,AUDIO,BITRATES,sourceFormats,bindQuality};
})();
