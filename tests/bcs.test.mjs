// node tests/bcs.test.mjs  (walking distances against scipy; needs data/raw/bcs/check.json from src/build_bcs.py)
import{readFileSync as r}from'fs';import assert from'assert';import{graph,search,COST,melt,rate,share,LIM}from'../bcs/core.js';
const D=JSON.parse(r('bcs/town.json')),C=JSON.parse(r('data/raw/bcs/check.json')),g=graph(D.nodes.length/2,D.edges);let n=0;const t=Date.now();
for(let i=0;i<C.stores;i++){const{d}=search(g,D.stores[i].k,COST.walk);C.homes.forEach((h,j)=>{const m=C.m[i][j];m===null?assert(d[h]===Infinity):assert(Math.abs(d[h]-m)<1.5,`${i},${h}: ${d[h]} vs ${m}`);n++})}
console.log(n,'walking distances match scipy;',((Date.now()-t)/C.stores).toFixed(0),'ms per store');
const flat=melt([[30]],0,()=>100,{});assert(Math.abs(flat.f-30*rate(100))<1e-9);const long=melt([[60]],0,()=>100,{});assert(Math.abs(long.soup-LIM[2]/rate(100))<1e-6);assert(melt([[30]],0,()=>100,{bag:true}).f<flat.f);console.log('melting checks pass')

// Published melting tests (docs/how-it-works.md). Areas come from sample weight and density, for a cylinder as tall as it is wide.
const cyl=(m,rho)=>1.5*Math.PI*(4*m/rho/Math.PI)**(2/3),W=share(21,.08,cyl(.08,649)),F=share(22,.02,cyl(.02,1100/1.51));
assert(1/W>70&&1/W<90,'80 g at 21 C should finish at about 75-85 min');assert(1/F<90,'20 g at 22 C should finish within 90 min');
assert(Math.abs(20*W-14.5*F)<.1,'first drips should come at a similar share of a full melt in both studies');
console.log(`lab checks pass: 80 g done at ${(1/W).toFixed(0)} min, 20 g at ${(1/F).toFixed(0)} min; first drips at ${(20*W).toFixed(2)}-${(30*W).toFixed(2)} and ${(14.5*F).toFixed(2)} of a full melt`)
