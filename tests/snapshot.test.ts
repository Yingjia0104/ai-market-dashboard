import { strict as assert } from 'node:assert';
import { calculateSnapshot } from '../lib/snapshot';
const point=(date:string,close:number|null,marketCap:number|null)=>({date,close,marketCap});
const data={asOf:'2026-01-05',source:'test',generatedAt:'test',sessions:['2025-12-31','2026-01-02','2026-01-05'],histories:{
  NVDA:[point('2025-12-31',100,1000),point('2026-01-02',110,1100),point('2026-01-05',99,990)],
  AMD:[point('2025-12-31',50,500),point('2026-01-05',55,550)],
  'I:NDX':[point('2025-12-31',100,null),point('2026-01-02',102,null),point('2026-01-05',103,null)]
}};
const s=calculateSnapshot(data);
assert(Math.abs(s.quotes.NVDA.returns['1D']!+0.1)<1e-10);
assert(Math.abs(s.quotes.NVDA.returns.YTD!+0.01)<1e-10);
assert.equal(s.quotes.AMD.returns.YTD,null);
assert.equal(s.core.returns['1D'],undefined);
assert.equal(s.groups.gpu.returns['1D'],undefined);
assert.equal(s.groups.gpu.breadth,0);
assert.equal(s.groups.gpu.breadthValid,1);
assert(Math.abs(s.benchmarks.NDX.returns.YTD!-0.03)<1e-10);
assert.equal(s.benchmarks.SOX.returns['1D'],null);
assert.throws(()=>calculateSnapshot({...data,asOf:'2026-01-06'}));
console.log('OK: session-aligned returns, missing data, benchmarks and sector breadth');
