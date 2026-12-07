import type { DailyPoint } from './provider';
/** Strict complete-coverage weighting: missing any constituent value makes the day unavailable.
 * Histories must use split-adjusted prices without dividend adjustment, and point-in-time market cap.
 * Callers provide the actual ordered trading sessions and the correct historical membership. */
export function dailyIndexReturn(tickers:string[], previous:Record<string,DailyPoint|undefined>, current:Record<string,DailyPoint|undefined>):number|null {
  const unique = [...new Set(tickers)];
  if (!unique.length) return null;
  let total=0, weighted=0;
  for (const symbol of unique) {
    const p=previous[symbol], c=current[symbol];
    if (!p || !c || p.close===null || c.close===null || p.marketCap===null || !Number.isFinite(p.close) || !Number.isFinite(c.close) || !Number.isFinite(p.marketCap) || p.close<=0 || c.close<=0 || p.marketCap<=0) return null;
    total+=p.marketCap; weighted+=p.marketCap*(c.close/p.close-1);
  }
  return total>0 ? weighted/total : null;
}
/** Compound daily returns; null propagates for any gap, never silently filling it with zero. */
export function compoundReturns(returns: Array<number|null>):number|null {
  if (!returns.length || returns.some(r=>r===null || !Number.isFinite(r) || r < -1)) return null;
  return returns.reduce<number>((a,r)=>a*(1+(r as number)),1)-1;
}
/** Breadth uses only valid observations and differs from strict index-return coverage. */
export function advanceRatio(returns:Array<number|null>):number|null {
  const valid=returns.filter((x):x is number=>x!==null && Number.isFinite(x));
  return valid.length ? valid.filter(x=>x>0).length/valid.length : null;
}
