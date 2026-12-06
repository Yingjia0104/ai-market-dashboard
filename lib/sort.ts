import type { Quote, Period } from './provider';
export type Sort = { key:string; asc:boolean };
/** Sort unavailable numeric values last in either direction, keeping their original order. */
export function sortTickers(tickers:string[],sort:Sort,quotes:Record<string,Quote>):string[] {
  if(sort.key==='ticker')return [...tickers].sort((a,b)=>sort.asc?a.localeCompare(b):b.localeCompare(a));
  const numeric=(ticker:string):number|null=>{const q=quotes[ticker];if(!q)return null;const v=sort.key==='price'?q.price:sort.key==='marketCap'?q.marketCap:q.returns[sort.key as Period];return typeof v==='number'&&Number.isFinite(v)?v:null};
  return [...tickers].sort((a,b)=>{const x=numeric(a),y=numeric(b);if(x===null)return y===null?0:1;if(y===null)return -1;return sort.asc?x-y:y-x});
}
