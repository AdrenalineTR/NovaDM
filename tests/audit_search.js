const fs=require('fs'),vm=require('vm'),assert=require('assert');
const js=fs.readFileSync(process.argv[2],'utf8');
const line=js.slice(js.indexOf('let query='),js.indexOf('el("empty").hidden'));
const helper=js.match(/^function searchKey.*$/m)?.[0]||'';
for (const [name,query] of [['INSTALL.exe','install'],['İNDİR','indir'],['IŞIK','ışık']]){
 const result=vm.runInNewContext(helper+'\n'+line+'jobs.length',{filter:'all',all:[{name,url:'',source:''}],el:()=>({value:query})});
 assert.equal(result,1,name+' / '+query);
}
