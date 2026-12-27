const fs=require("fs"),assert=require("node:assert/strict"),vm=require("node:vm");
const js=fs.readFileSync(__dirname+"/../NovaDM/app.js","utf8");
const html=fs.readFileSync(__dirname+"/../NovaDM/index.html","utf8");
const link={hidden:true};
vm.runInNewContext(js.slice(0,js.indexOf('const labels=')),{sessionStorage:{getItem:()=>null},document:{querySelector:()=>null,getElementById(id){assert.equal(id,'coffee');return link}}});
assert.equal(link.href,'https://buymeacoffee.com/adrenalinetr');
assert.equal(link.hidden,false);
assert.match(html,/id="coffee"[^>]+rel="noopener noreferrer"[^>]+referrerpolicy="no-referrer"/);
assert(html.includes("Öneri 3 €"));
