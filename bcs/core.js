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
export function search(g,src,cost){const d=new Float64Array(g.n).fill(Infinity),prev=new Int32Array(g.n).fill(-1),hk=[],hv=[];d[src]=0;
 const push=(k,v)=>{let i=hk.length;hk.push(k);hv.push(v);while(i){const p=(i-1)>>1;if(hk[p]<=k)break;hk[i]=hk[p];hv[i]=hv[p];i=p}hk[i]=k;hv[i]=v};
 const pop=()=>{const k=hk[0],v=hv[0],K=hk.pop(),V=hv.pop(),n=hk.length;if(n){let i=0;for(;;){let c=2*i+1;if(c>=n)break;if(c+1<n&&hk[c+1]<hk[c])c++;if(hk[c]>=K)break;hk[i]=hk[c];hv[i]=hv[c];i=c}hk[i]=K;hv[i]=V}return[k,v]};
 push(0,src);while(hk.length){const[k,u]=pop();if(k>d[u])continue;for(let p=g.ptr[u];p<g.ptr[u+1];p++){const x=k+cost(g.m[p],g.c[p]),v=g.to[p];if(x<d[v]){d[v]=x;prev[v]=u;push(x,v)}}}return{d,prev}}
// Heat absorbed on the way home: segs [[minutes, inside], ...] starting at minute t; temp(minute) in F
export function melt(segs,t,temp,o){let f=0,x=0,soup=null;for(const[d,cabin]of segs)for(let r=d;r>0;){const n=Math.min(1,r),F=cabin?cabin(x+n/2,temp(t+x)):temp(t+x+n/2),q=rate(F,o);if(soup===null&&f+q*n>=LIM[2])soup=x+(LIM[2]-f)/q;f+=q*n;x+=n;r-=n}return{f,soup,min:x}}

// Hand-drawn tower: flat colour sits slightly off its ink outline; heat squashes scoops, then drips, then puddles
export const FL=['#fbf0c4','#e08aa2','#ee9a35','#f8d93f','#5f9e4b','#a8d5ea','#f4bd7c','#7a4630'], rnd=n=>{const v=Math.sin(n*127.1+3)*43758.5;return v-Math.floor(v)};
const ink=(d,w=3)=>`<path d="${d}" fill="none" stroke="var(--ink)" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const both=(d,c)=>`<path d="${d}" fill="${c}" transform="translate(3 3)"/>`+ink(d);
function scoop(i,x,y,w,h,m){const c=FL[i],r=k=>rnd(i*31+k),top=`M${x-w} ${y}C${x-w-3} ${y-h*1.0} ${x-w*.62} ${y-h*1.38} ${x+r(1)*6-3} ${y-h*1.38}S${x+w+4} ${y-h*.95} ${x+w} ${y}Z`;
 const n=7,W=w*1.17,s=2*W/n;let d=`M${x-W} ${y-3}`;for(let k=0;k<n;k++)d+=`q${s/2} ${-(7+r(k)*5)*(1-m*.5)} ${s} ${k%2?2:-2}`;d+=`q7 9 -4 13`;for(let k=0;k<n;k++)d+=`q${-s/2} ${9+r(k+9)*8} ${-s} ${k%2?-1:1}`;d+='q-9 -5 4 -14Z';
 const cr=h<16?'':ink(`M${x-w*.55} ${y-h*.72}q${w*.3} ${-h*.3} ${w*.62} ${-h*.2}M${x-w*.1} ${y-h*.5}q${w*.25} ${-h*.18} ${w*.6} ${h*.02}M${x-w*.62} ${y-h*.38}q${w*.12} ${-h*.1} ${w*.26} ${-h*.08}`,2);
 return both(top,c)+cr+both(d,c)}
export function cone(f){const m=Math.min(f/LIM[2],1),q=m**1.4,over=Math.max(0,Math.min(f/LIM[2]-.35,1)),gap=47-36*q,w=58+14*q,h=40-28*q,B=402;let o='';
 const R=20,sx=338,sy=30,F='#f8d93f';o+=both(`M${sx-R} ${sy}C${sx-R} ${sy-28} ${sx+R+2} ${sy-26} ${sx+R} ${sy+1}S${sx-R} ${sy+27} ${sx-R} ${sy}Z`,F)+ink([...Array(8)].map((_,k)=>{const a=k*.785+.2,c=Math.cos(a),s=Math.sin(a);return`M${sx+c*31} ${sy+s*31}L${sx+c*(39+m*9)} ${sy+s*(39+m*9)}`}).join(''));
 if(over>.02)[[5,1],[1,.74],[3,.48],[0,.24]].forEach(([c,k])=>{const a=(40+over*125)*k,b=(5+over*20)*k,y=612;o+=both(`M${200-a} ${y}C${200-a} ${y-b*1.3} ${200-a*.3} ${y-b*.8} ${200} ${y-b}S${200+a+6} ${y-b*1.2} ${200+a} ${y+2}S${200+a*.4} ${y+b*.9} ${200-6} ${y+b}S${200-a-4} ${y+b*1.1} ${200-a} ${y}Z`,FL[c])});
 const C=`M144 ${B}Q200 ${B-10} 256 ${B}L206 608Q200 617 194 608Z`;let g='';for(let k=-3;k<9;k++)g+=`M${110+k*24} ${B-10}l90 215M${290-k*24} ${B-10}l-90 215`;
 o+=`<clipPath id="cc"><path d="${C}"/></clipPath><path d="${C}" fill="#dba25c" transform="translate(3 3)"/><g clip-path="url(#cc)">${ink(g,2)}</g>`+ink(C);
 for(let i=0;i<8;i++){const x=200+Math.sin(i*1.9)*4+q*Math.sin(i*1.3+.6)*12+q*i*2.2,y=B+4-i*gap,ww=w-i*1.5;
  if(m>.18)[-.75,.1,.8].forEach((k,z)=>{const l=(m-.18)*(26+rnd(i*7+z)*(i?46:120));if((i+z)%2&&i)return;const X=x+k*ww,v=6+rnd(i+z)*3;o+=both(`M${X-v} ${y+4}V${y+8+l}q${v} ${v*1.8} ${2*v} 0V${y+4}`,FL[i])});
  o+=scoop(i,x,y,ww,h,m)}
 return o}
