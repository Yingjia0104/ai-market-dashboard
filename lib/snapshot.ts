import type { Period, Quote, DailyPoint } from './provider';
import { advanceRatio } from './index-engine';
import { ALL_TICKERS, SECTORS, uniqueTickers } from './universe';

export type Returns = Partial<Record<Period,number|null>>;
export type Scope = { returns:Returns; breadth:number|null; breadthValid?:number; breadthTotal?:number };
export type StaticSnapshot = {
  asOf:string|null; source:string|null; generatedAt:string|null;
  quotes:Record<string,Quote>; core:Scope;
  sectors:Record<string,Scope>; groups:Record<string,Scope>;
  benchmarks:Record<string,Scope>;
};
export type NormalizedInput = {
  asOf:string; source:string; generatedAt:string;
  sessions:string[]; histories:Record<string,DailyPoint[]>;
};
const periods: Array<[Period,number]> = [['1D',1],['5D',5],['10D',10],['20D',20],['60D',60],['120D',120],['250D',250]];
const blankScope=():Scope=>({returns:{},breadth:null});
export const emptySnapshot:StaticSnapshot={asOf:null,source:null,generatedAt:null,quotes:{},core:blankScope(),sectors:{},groups:{},benchmarks:{}};

/** Every period is tied to the same explicit exchange session calendar.
 * A missing session, zero price, or unavailable starting date produces null. */
export function calculateSnapshot(input:NormalizedInput):StaticSnapshot {
  const sessions=[...new Set(input.sessions.filter(d=>d<=input.asOf))].sort();
  if(sessions.at(-1)!==input.asOf) throw new Error('asOf must be a trading session');
  const last=sessions.length-1, currentYear=input.asOf.slice(0,4);
  const ytdBase=sessions.findLastIndex(d=>d.slice(0,4)<currentYear);
  const map:Record<string,Record<string,DailyPoint>>={};
  for(const [ticker,history] of Object.entries(input.histories)) {
    map[ticker]={};
    for(const point of history) {
      if(map[ticker][point.date]) throw new Error(`Duplicate daily point: ${ticker} ${point.date}`);
      map[ticker][point.date]=point;
    }
  }
  const valid=(n:number|null|undefined):n is number=>typeof n==='number'&&Number.isFinite(n)&&n>0;
  const stockReturn=(ticker:string,base:number):number|null=>{
    if(base<0)return null;
    for(let i=base;i<=last;i++) if(!valid(map[ticker]?.[sessions[i]]?.close)) return null;
    return map[ticker][sessions[last]].close!/map[ticker][sessions[base]].close!-1;
  };
  const quotes:Record<string,Quote>={};
  for(const ticker of ALL_TICKERS) {
    const current=map[ticker]?.[input.asOf];
    const returns:Returns={};
    for(const [period,n] of periods)returns[period]=stockReturn(ticker,last-n);
    returns.YTD=stockReturn(ticker,ytdBase);
    quotes[ticker]={ticker,price:valid(current?.close)?current.close:null,marketCap:valid(current?.marketCap)?current.marketCap:null,returns,updatedAt:input.asOf};
  }
  const scope=(members:string[]):Scope=>{
    const dailyReturns=members.map(t=>quotes[t]?.returns['1D']??null);
    return {returns:{},breadth:advanceRatio(dailyReturns),breadthValid:dailyReturns.filter(x=>x!==null&&Number.isFinite(x)).length,breadthTotal:members.length};
  };
  const sectors:Record<string,Scope>={},groups:Record<string,Scope>={};
  for(const sector of SECTORS) {
    if(sector.aggregate)sectors[sector.id]=scope(uniqueTickers(sector.groups));
    for(const group of sector.groups) groups[group.id]=scope(group.tickers);
  }
  const benchmarks:Record<string,Scope>={};
  for(const ticker of ['NDX','SOX']) {
    const returns:Returns={};
    for(const [period,n] of periods)returns[period]=stockReturn('I:'+ticker,last-n);
    returns.YTD=stockReturn('I:'+ticker,ytdBase);
    benchmarks[ticker]={returns,breadth:null};
  }
  return {asOf:input.asOf,source:input.source,generatedAt:input.generatedAt,quotes,core:blankScope(),sectors,groups,benchmarks};
}
