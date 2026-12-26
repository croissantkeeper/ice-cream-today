// Bus trips from bcs/bus.json (src/bcs_bus.py). Times are minutes from midnight. Checked by tests/bus.test.mjs
export const RIDES=3,CHANGE=5,REACH=1000;
// Hops between stops on one day, in order of departure
export function day(B,date){const S=B.days[date]||[],c=[];let n=0;const trips=[];
 for(const s of S){const a=B.services[s];for(let i=0;i<a.length;i+=3){const[r,st,on,off]=B.patterns[a[i]],q=B.profiles[a[i+1]],t0=a[i+2],id=n++;trips.push(r);for(let j=0;j+1<st.length;j++)c.push([t0+q[j],t0+q[j+1],st[j],st[j+1],id,+on[j],+off[j+1],j])}}
 c.sort((a,b)=>a[0]-b[0]||a[4]-b[4]||a[7]-b[7]);return{c,n,trips}}
// Ride out from access [[stop, metres], ...] at minute t. pace: metres a minute
export function ride(B,D,access,t,pace,max=200){const N=B.stops.length,K=RIDES,ready=[],best=[],on=[];for(let k=0;k<=K;k++){ready.push(Array(N).fill(null));best.push(Array(N).fill(null));on.push(Array(D.n).fill(null))}
 for(const[s,m]of access){const a=t+m/pace+1;if(!ready[0][s]||a<ready[0][s].t)ready[0][s]={t:a,m}}
 let lo=0,hi=D.c.length;while(lo<hi){const m=(lo+hi)>>1;D.c[m][0]<t?lo=m+1:hi=m}
 for(let i=lo;i<D.c.length;i++){const[dep,arr,u,v,id,can,off]=D.c[i];if(dep>t+max+60)break;
  for(let k=0;k<K;k++){if(!on[k][id]&&can&&dep<=t+max){const r=ready[k][u];if(r&&r.t<=dep)on[k][id]={u,dep,r}}
   const b=on[k][id];if(b&&off&&(!best[k+1][v]||arr<best[k+1][v].arr)){const x=best[k+1][v]={arr,id,b,v,route:D.trips[id]};
    const put=(s,m)=>{const a=arr+m/pace+1;if(!ready[k+1][s]||a<ready[k+1][s].t)ready[k+1][s]={t:a,m,x}};put(v,0);for(const[s,m]of B.foot[v])put(s,m)}}}
 return best}
// Best way to finish at egress [[stop, metres], ...]; every change must save CHANGE minutes
export function finish(best,egress,pace){let w=null;for(let k=1;k<best.length;k++)for(const[s,m]of egress){const x=best[k][s];if(!x)continue;const at=x.arr+m/pace,c=at+(k-1)*CHANGE;if(!w||c<w.c-1e-9)w={c,at,k,m,x}}
 if(!w)return null;const legs=[];for(let x=w.x;x;x=x.b.r.x)legs.unshift({id:x.id,route:x.route,from:x.b.u,dep:x.b.dep,to:x.v,arr:x.arr,walk:x.b.r.m});return{legs,at:w.at,end:w.m,cost:w.c}}
