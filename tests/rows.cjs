const fs=require('fs'),assert=require('assert'),{JSDOM}=require('jsdom')
const read=f=>fs.readFileSync(process.argv[2]+'/'+f,'utf8')
const dom=new JSDOM(read('index.html'),{url:'http://127.0.0.1:17839/',runScripts:'outside-only'})
const w=dom.window
w.NovaLang={watch(){},t:x=>x,use(){}}
w.eval(read('app.js').split('function field(')[0]+';window.draw=render;window.model=state')
const job={name:'x.mp4',url:'a',status:'Dönüştürülüyor',kind:'convert',progress:15}
w.model.jobs=[{...job,id:'1'},{...job,id:'2'}]
w.draw()
const root=w.document.querySelector('#jobs'),first=root.firstChild,second=root.lastChild,button=first.querySelector('button')
button.focus()
w.draw()
assert(root.firstChild===first,'unchanged row replaced')
w.model.jobs[0].message="working";w.model.jobs[0].progress=42;w.draw()
assert(first.textContent.includes('42%'))
assert(root.lastChild===second && w.document.activeElement===button,'lost focus')
w.model.jobs.reverse();w.draw();assert(root.firstChild===second)
w.model.jobs.pop();w.draw();assert(root.children.length===1)
dom.window.close()
