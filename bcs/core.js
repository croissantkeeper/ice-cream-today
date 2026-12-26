// Shared logic for the page and tests/bcs.test.mjs
export const LIM=[.15,.4,.7], SIZES=[{m:.30,a:.041},{m:.80,a:.075},{m:.07,a:.013}];
export const state=f=>f<LIM[0]?0:f<LIM[1]?1:f<LIM[2]?2:3;
// Share of a full melt absorbed per minute at air temperature F. U is fitted to published melting tests; see docs/how-it-works.md
export const U=9.5, FREEZE=-2.5, HEAT=195000;
export const share=(C,m,a)=>U*a*Math.max(C-FREEZE,0)*60/(m*HEAT);
export const rate=(F,{size=0,bag=false,k=1}={})=>k*(bag?.35:1)*share((F-32)/1.8,SIZES[size].m,SIZES[size].a);

// Compact adjacency lists from [u,v,metres,class,...]
export function graph(n,e){const deg=new Int32Array(n+1);for(let i=0;i<e.length;i+=4){deg[e[i]+1]++;deg[e[i+1]+1]++}for(let i=0;i<n;i++)deg[i+1]+=deg[i];
 const at=deg.slice(),to=new Int32Array(e.length/2),m=new Float64Array(e.length/2),c=new Uint8Array(e.length/2);
 for(let i=0;i<e.length;i+=4)for(const[a,b]of[[e[i],e[i+1]],[e[i+1],e[i]]]){const p=at[a]++;to[p]=b;m[p]=e[i+2];c[p]=e[i+3]}return{n,ptr:deg,to,m,c}}
// Class 0 motorway, 1 trunk, 2-6 smaller roads, 7 people only. Walking and biking are in metres, driving in minutes.
const MPH=[60,50,35,35,30,22,12];
export const COST={walk:(m,c)=>c<2?Infinity:m,bike:(m,c)=>c<2?Infinity:m,drive:(m,c)=>c>6?Infinity:m/(MPH[c]*26.82)};
// src is a node, or a list of [node, starting cost] to get the nearest of several
export function search(g,src,cost){const d=new Float64Array(g.n).fill(Infinity),prev=new Int32Array(g.n).fill(-1),hk=[],hv=[];
 const push=(k,v)=>{let i=hk.length;hk.push(k);hv.push(v);while(i){const p=(i-1)>>1;if(hk[p]<=k)break;hk[i]=hk[p];hv[i]=hv[p];i=p}hk[i]=k;hv[i]=v};
 const pop=()=>{const k=hk[0],v=hv[0],K=hk.pop(),V=hv.pop(),n=hk.length;if(n){let i=0;for(;;){let c=2*i+1;if(c>=n)break;if(c+1<n&&hk[c+1]<hk[c])c++;if(hk[c]>=K)break;hk[i]=hk[c];hv[i]=hv[c];i=c}hk[i]=K;hv[i]=V}return[k,v]};
 for(const[s,c]of typeof src==='number'?[[src,0]]:src)if(c<d[s]){d[s]=c;push(c,s)}while(hk.length){const[k,u]=pop();if(k>d[u])continue;for(let p=g.ptr[u];p<g.ptr[u+1];p++){const x=k+cost(g.m[p],g.c[p]),v=g.to[p];if(x<d[v]){d[v]=x;prev[v]=u;push(x,v)}}}return{d,prev}}

// What you carry. kg, m2, J/kgK, start in C, g = kg of ice, grip = how much of a hand's heat gets in. Sizes are assumed
const ICE=['still hard','a bit soft','half melted','soup'],COLD=['full of ice','a bit watery','watery','no longer cold'],HOT=['still hot','warm','lukewarm','cold'];
export const FOOD={pint:{n:'Pint',u:'ice cream',ice:SIZES[0],grip:.5,w:ICE},tub:{n:'Big tub',u:'1.5 quarts',ice:SIZES[1],grip:.5,w:ICE},bar:{n:'Ice cream bar',u:'one',ice:SIZES[2],grip:0,w:ICE},
 iced:{n:'Iced coffee',u:'16 oz',m:.47,a:.036,c:4000,T:2,g:.12,grip:1,shop:1,w:COLD},hot:{n:'Hot coffee',u:'16 oz',m:.47,a:.036,c:4180,T:75,grip:.5,shop:1,w:HOT}};
// CUP: W/m2K for a cup, assumed. HAND: about 0.33 W/K at 32 C, from one home test. BAG: share of heat an insulated bag lets in, assumed
export const CUP=10,HAND=.33,BAG=.35,HOTC=[60,50,38],toF=c=>c*1.8+32;
// segs [[minutes, cabin?], ...] from minute t; temp(minute) in F. v = share of the ice melted (may pass 1), or C for hot coffee
export function carry(f,segs,t,temp,{hold='bag',k=1}={}){let v=f.T===undefined||f.g?0:f.T,x=0,soup=null;const b=hold==='cool'?BAG:1,hand=hold==='hand'?HAND*f.grip*60:0,mc=f.m*f.c;
 for(const[d,cabin]of segs)for(let r=d;r>0;){const n=Math.min(1,r),C=((cabin?cabin(x+n/2,temp(t+x)):temp(t+x+n/2))-32)/1.8,was=v;
  if(f.ice){v+=n*(k*b*share(C,f.ice.m,f.ice.a)+hand*(32-FREEZE)/(f.ice.m*HEAT));if(soup===null&&v>=LIM[2])soup=x+n*(LIM[2]-was)/(v-was)}
  else if(f.g){const L=f.g*334e3,T=f.T+Math.max(0,v-1)*L/mc;v=Math.max(0,v+n*(CUP*f.a*60*b*(C-T)+hand*(32-T))/L)}
  else v=C+(v-C)*Math.exp(-CUP*f.a*60*b*n/mc)+hand*(32-v)*n/mc;
  x+=n;r-=n}
 const s=f.ice?state(v):f.g?(v<.25?0:v<.7?1:(v-1)*f.g*334e3/mc<10?2:3):v>=HOTC[0]?0:v>=HOTC[1]?1:v>=HOTC[2]?2:3;
 return{v,s,soup,min:x,h:Math.max(.03,Math.min(1,f.ice?1-v/.9:f.g?1-v/1.8:(v-20)/55))}}
