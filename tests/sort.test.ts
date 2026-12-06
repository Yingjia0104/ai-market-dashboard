import { strict as assert } from 'node:assert';
import { sortTickers } from '../lib/sort';
import type { Quote } from '../lib/provider';
const q=(ticker:string,price:number|null,marketCap:number|null):Quote=>({ticker,price,marketCap,returns:{'1D':price},updatedAt:null});
const data={A:q('A',1,100),B:q('B',3,200),C:q('C',null,null)};
assert.deepEqual(sortTickers(['A','C','B'],{key:'marketCap',asc:false},data),['B','A','C']);
assert.deepEqual(sortTickers(['A','C','B'],{key:'price',asc:true},data),['A','B','C']);
assert.deepEqual(sortTickers(['A','C','B'],{key:'1D',asc:false},data),['B','A','C']);
console.log('OK: numeric sorting and missing values');
