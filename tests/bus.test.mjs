// for i in 0 1 2 3; do python3 tests/bus_check.py $i & done; wait; node tests/bus.test.mjs
import{readFileSync as r,existsSync}from'fs';import assert from'assert';import{day,ride,finish}from'../bcs/bus.js';
const B=JSON.parse(r('bcs/bus.json')),days={};let n=0,none=0,ms=0,bad=0;
for(const i of[0,1,2,3]){const f=`data/raw/bcs/bus_check${i}.json`;if(!existsSync(f))continue;for(const[d,a,e,t,want]of JSON.parse(r(f))){const D=days[d]??=day(B,d),s=performance.now(),q=finish(ride(B,D,a,t,80),e,80);ms+=performance.now()-s;n++;
 if(want===null){none++;if(q&&q.legs.at(-1).dep<=t+200)bad++;continue}if(!q||Math.abs(q.cost-want)>1e-6){if(bad++<5)console.log(d,t,want,q?.cost,JSON.stringify(q?.legs))}
 if(q)q.legs.forEach((l,j)=>{assert(l.dep<=l.arr);if(j)assert(l.dep>=q.legs[j-1].arr+1)})}}
assert(n);assert.equal(bad,0);console.log(`${n} bus trips match the second search (${none} with no bus), ${(ms/n).toFixed(1)} ms each`);
