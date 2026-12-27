"use strict";
// Execute actual extension background code with WebExtension API callbacks mocked.
// Python's test_browser.py provides the local test endpoint.
const fs=require("fs"),path=require("path"),vm=require("vm"),assert=require("node:assert/strict");
const base=path.join(__dirname,"..","extensions","src");
const pair=process.argv[2];
if(!pair)throw Error("A local test pairing code is required.");
const store={},listeners={},items=[];
const event=name=>({addListener(fn){listeners[name]=fn}});
const chrome={
 runtime:{sendNativeMessage(name,req,cb){assert.equal(name,"com.novadm.bridge");assert.equal(req.action,"connect");cb({ok:true,code:pair,version:"0.3.0",media_ready:true})},id:"abcdefghijklmnopabcdefghijklmnop",getURL:p=>"chrome-extension://abcdefghijklmnopabcdefghijklmnop/"+p,
  onMessage:event("message"),onInstalled:event("installed"),onStartup:event("startup")},
 storage:{local:{get(k,cb){cb({...store})},set(obj,cb){Object.assign(store,obj);cb()},remove(k,cb){delete store[k];cb()}}},
 contextMenus:{removeAll(cb){items.length=0;cb()},create(obj,cb){items.push(obj);cb()},onClicked:event("context")},
 action:{setBadgeText(o,cb){cb()},setBadgeBackgroundColor(o,cb){cb()},setTitle(o,cb){cb()}},
 tabs:{sendMessage(id,msg,cb){cb({ok:true})}},
};
const origin="chrome-extension://abcdefghijklmnopabcdefghijklmnop";
const ctx=vm.createContext({chrome,URL,AbortController,setTimeout,clearTimeout,console,fetch:(u,c)=>fetch(u,{...c,headers:{...c.headers,Origin:origin}})});
for(const name of ["common.js","background.js"])vm.runInContext(fs.readFileSync(path.join(base,name),"utf8"),ctx,{filename:name});
const popup={id:chrome.runtime.id,url:chrome.runtime.getURL("popup.html")},content={id:chrome.runtime.id,url:"https://example.com/video",tab:{id:1}};
function message(req,sender=popup){return new Promise(resolve=>{assert.equal(listeners.message(req,sender,resolve),true)})}
(async()=>{
 listeners.installed();
 assert(items.find(x=>x.id==="video-1080"));
 for(const q of ["1440","2160"])assert(items.find(x=>x.id==="video-"+q));
 assert(items.find(x=>x.id==="audio-original"));
 assert(items.find(x=>x.id==="nova-link"));
 assert.equal((await message({type:"pair",code:"not-a-code"})).ok,false);
 assert.equal((await message({type:"pair",code:pair},content)).ok,false);
 assert.equal((await message({type:"pair",code:pair})).ok,true);
 assert.equal((await message({type:"status"})).ok,true);
 assert.equal((await message({type:"overlay-settings"},content)).ok,true);
 assert.equal((await message({type:"status"},content)).ok,false);
 assert.equal((await message({type:"save-settings",host:"example.com",blocked:true})).blockedHosts[0],"example.com");
 assert.equal((await message({type:"save-settings",host:"example.com",blocked:false})).blockedHosts.length,0);
 const first=await message({type:"enqueue",job:{kind:"media",url:"https://example.com/owned-video",mode:"video",quality:"1080"}},content);
 assert.equal(first.ok,true);assert.equal(first.status,"Kuyrukta");
 const dup=await message({type:"enqueue",job:{kind:"media",url:"https://example.com/owned-video",mode:"video",quality:"1080"}},content);
 assert.equal(dup.id,first.id);assert.equal(dup.duplicate,true);
 const progress=await message({type:"job-status",id:first.id},content);
 const control=(action,id=first.id,sender=content)=>message({type:"job-action",id,action,tabId:1},sender);
 assert.equal((await control("pause")).status,"Duraklatıldı");
 assert.equal((await control("resume",first.id,popup)).status,"Kuyrukta");
 assert.equal((await control("remove")).ok,false);
 assert.equal((await control("pause","bad")).ok,false);
 assert.equal(progress.id,first.id);assert.equal(progress.progress,0);
 assert.equal((await message({type:"enqueue",job:{kind:"media",url:"https://example.com/owned-audio",mode:"audio",audio_format:"original",quality:"320"}},content)).ok,true);
 assert.equal((await message({type:"enqueue",job:{kind:"media",url:"https://example.com/owned-video",mode:"video",quality:"4320"}},content)).ok,false);
 assert.equal((await message({type:"enqueue",job:{kind:"file",url:"file:///private"}},content)).ok,false);
 await listeners.context({menuItemId:"nova-link",linkUrl:"https://example.com/owned-file.zip"},{id:1});
 assert.equal((await message({type:"disconnect"})).ok,true);
 assert.equal((await message({type:"status"})).ok,false);
 assert.equal((await message({type:"auto-connect"})).ok,true);
 assert.equal((await message({type:"status"})).ok,true);
 assert.equal(ctx.Nova.resolveMedia("https://example.com/page","https://example.com/media.mp4"),"https://example.com/media.mp4");
 assert.equal(ctx.Nova.resolveMedia("https://www.youtube.com/watch?v=example","blob:https://www.youtube.com/example"),"https://www.youtube.com/watch?v=example");
 console.log("WebExtension background messages, quality limits, menus and local queue: PASS");
})().catch(e=>{console.error(e);process.exitCode=1});
