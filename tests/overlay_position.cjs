const fs=require('fs'),assert=require('assert/strict'),src=fs.readFileSync('extensions/src/content.js','utf8');
const style={},cls={},host={classList:{toggle:(name,v)=>cls[name]=v},style:{setProperty:(k,v)=>style[k]=v}};
const youtube=true,trigger={querySelector:()=>({scrollWidth:measure}),offsetWidth:188,offsetHeight:40},document={},innerHeight=1080;
let innerWidth,preview,moved,measure=96;
eval(src.slice(src.indexOf(' function place('),src.indexOf(' function resetPage('))+`
let count=0;
for(measure of [72,91,136,166])for(innerWidth of [360,600,1280,1920])for(preview of [null,{}])for(let x of [4,innerWidth/2-21,innerWidth/2,innerWidth-44]){
 moved={x,y:55};place({});
 assert.equal(parseInt(style["--fit"]),measure+46);assert.equal(style.width,'40px');
 assert.equal(cls['expand-left'],x+20>innerWidth/2);
 assert.equal(parseInt(style.left),x);
 assert.equal(parseInt(style['--space']),cls['expand-left']?x+36:innerWidth-x-4);
 count++;
}
console.log(count+' position tests passed');
`);
assert(src.includes('width:max-content')&&src.includes('flex-direction:row-reverse')&&src.includes('flex-direction:row;'));
assert(!src.includes('--expand,184px'));
