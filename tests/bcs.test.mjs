// node tests/bcs.test.mjs  (walking distances against scipy; needs data/raw/bcs/check.json from src/build_bcs.py)
import{readFileSync as r}from'fs';import assert from'assert';import{graph,search,COST,melt,rate,LIM}from'../bcs/core.js';
const D=JSON.parse(r('bcs/town.json')),C=JSON.parse(r('data/raw/bcs/check.json')),g=graph(D.nodes.length/2,D.edges);let n=0;const t=Date.now();
for(let i=0;i<C.stores;i++){const{d}=search(g,D.stores[i].k,COST.walk);C.homes.forEach((h,j)=>{const m=C.m[i][j];m===null?assert(d[h]===Infinity):assert(Math.abs(d[h]-m)<1.5,`${i},${h}: ${d[h]} vs ${m}`);n++})}
console.log(n,'walking distances match scipy;',((Date.now()-t)/C.stores).toFixed(0),'ms per store');
const flat=melt([[30]],0,()=>100,{});assert(Math.abs(flat.f-30*rate(100))<1e-9);const long=melt([[60]],0,()=>100,{});assert(Math.abs(long.soup-LIM[2]/rate(100))<1e-6);assert(melt([[30]],0,()=>100,{bag:true}).f<flat.f);console.log('melting checks pass')
