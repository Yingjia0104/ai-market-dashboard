'use client';
import { useMemo, useState } from 'react';
import { ALL_TICKERS, COMPANY_ALIASES, COMPANY_NAMES, matchingGroups, SECTORS, uniqueTickers, type Sector, type Subsector } from '../lib/universe';
import { heat, percent, PERIODS } from '../lib/format';
import type { Scope, StaticSnapshot } from '../lib/snapshot';
import rawSnapshot from '../data/snapshot.json';
const snapshot = rawSnapshot as StaticSnapshot;
const noScope:Scope = {returns:{},breadth:null};
function breadthLabel(scope:Scope) {return scope.breadth==null?'—':`${(scope.breadth*100).toFixed(2)}%`}
function breadthTitle(scope:Scope) {return `当日有效行情 ${scope.breadthValid??0} / ${scope.breadthTotal??0} 只`}
function generatedEastern(iso:string|null) {return iso?new Intl.DateTimeFormat('zh-CN',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date(iso)):'—'}
import { sortTickers, type Sort } from '../lib/sort';

type View='sectors'|'stocks';
function ReturnCell({value,muted=false}:{value?:number|null;muted?:boolean}) {return <td className={'metric '+(muted?'muted':'')}><span className="heat" style={heat(value)}>{percent(value)}</span></td>}
function Summary({title,subtitle,scope}:{title:string;subtitle:string;scope?:Scope}) {return <div className="index-item"><div><strong>{title}</strong><small>{subtitle}</small></div><div className="index-numbers">{(['1D','YTD'] as const).map(period=>{const value=scope?.returns[period];const direction=value!=null&&Number.isFinite(value)?value>0?'up':value<0?'down':'':'';return <span key={period}>{period} <b className={direction}>{percent(value)}</b></span>})}</div></div>}
function SectorHead({sector,open,onToggle,onNavigate,scope}:{sector:Sector;open:boolean;onToggle:()=>void;onNavigate:()=>void;scope:Scope}) {return <tr className="sector-parent"><td className="sticky-name"><div className="sector-name"><button className="expand-btn" onClick={onToggle} aria-label={`${open?'收起':'展开'}${sector.name}`} aria-expanded={open}>{open?'▾':'▸'}</button><button className="name-button" onClick={onNavigate}>{sector.name}</button>{!sector.aggregate&&<span className="no-index">仅主题分类</span>}</div></td><td className="metric">{uniqueTickers(sector.groups).length}</td><td className="metric" title={breadthTitle(scope)}>{breadthLabel(scope)}{scope.breadthValid!=null&&<small className="breadth-detail"> 有效 {scope.breadthValid}/{scope.breadthTotal}</small>}</td></tr>}
function SectorChild({sector,group,onNavigate,scope}:{sector:Sector;group:Subsector;onNavigate:()=>void;scope:Scope}) {return <tr className="sector-child"><td className="sticky-name"><div className="subsector-name"><span className="sub-line"/><button className="name-button" onClick={onNavigate}>{group.name}</button><span className="group-count">{group.tickers.length}</span></div></td><td className="metric">{group.tickers.length}</td><td className="metric" title={breadthTitle(scope)}>{breadthLabel(scope)}{scope.breadthValid!=null&&<small className="breadth-detail"> 有效 {scope.breadthValid}/{scope.breadthTotal}</small>}</td></tr>}
export default function Home(){
  const [view,setView]=useState<View>('sectors');
  const [theme,setTheme]=useState<'light'|'dark'>('light');
  const [expanded,setExpanded]=useState<Set<string>>(()=>new Set(SECTORS.map(s=>s.id)));
  const [sectorId,setSectorId]=useState(SECTORS[0].id);
  const [groupId,setGroupId]=useState('all');
  const [query,setQuery]=useState('');
  const [sort,setSort]=useState<Sort>({key:'marketCap',asc:false});
  const quotes=snapshot.quotes;
  const sector=SECTORS.find(s=>s.id===sectorId)!;
  const selectedGroup=sector.groups.find(g=>g.id===groupId);
  const tickers=useMemo(()=>selectedGroup?selectedGroup.tickers:uniqueTickers(sector.groups),[sector,selectedGroup]);
  const filtered=useMemo(()=>sortTickers(tickers.filter(t=>`${t} ${COMPANY_NAMES[t]||''} ${COMPANY_ALIASES[t]||''}`.toLowerCase().includes(query.trim().toLowerCase())),sort,quotes),[tickers,query,sort,quotes]);
  function navigate(s:Sector,g?:Subsector){setSectorId(s.id);setGroupId(g?.id ?? (s.aggregate?'all':s.groups[0].id));setQuery('');setView('stocks')}
  function toggle(id:string){setExpanded(old=>{const x=new Set(old);x.has(id)?x.delete(id):x.add(id);return x})}
  function sortBy(key:string){setSort(old=>({key,asc:old.key===key?!old.asc:key==='ticker'}))}
  const sortSymbol=(key:string)=>sort.key===key?(sort.asc?' ▲':' ▼'):' ⇅';
  const scopeTitle=selectedGroup?.name ?? `${sector.name} · 全部`;
  const currentScope=(selectedGroup?snapshot.groups[selectedGroup.id]:snapshot.sectors[sector.id])??noScope;
  const dataStatus=snapshot.asOf ? `静态快照 · ${snapshot.source} · ${snapshot.asOf} 美股收盘` : '行情待接入';
  const priceCount=Object.values(quotes).filter(q=>q.price!=null).length;
  const dailyCount=Object.values(quotes).filter(q=>q.returns['1D']!=null).length;
  const longCount=Object.values(quotes).filter(q=>q.returns['250D']!=null).length;
  return <main className={`app ${theme}`}><div className="shell">
    <header className="topbar-v2"><div className="brand-v2"><span className="brand-mark-small">✳</span><strong>AI Market Monitor</strong><span className="brand-sep"/> <span>美股 AI 产业链</span></div><div className="top-right"><span><i className="status-dot"/>{dataStatus}</span><span className="updated">美东生成时间 · {generatedEastern(snapshot.generatedAt)}</span><button className="theme-toggle" onClick={()=>setTheme(theme==='light'?'dark':'light')} aria-label={theme==='light'?'切换深色模式':'切换浅色模式'}>{theme==='light'?'☾':'☼'}</button></div></header>
    <section className="index-strip" aria-label="指数概览"><Summary title="NASDAQ 100" subtitle="纳斯达克 100" scope={snapshot.benchmarks.NDX}/><Summary title="SOX" subtitle="费城半导体指数" scope={snapshot.benchmarks.SOX}/></section>
    <nav className="main-tabs" aria-label="页面导航"><button className={view==='sectors'?'selected':''} onClick={()=>setView('sectors')}>板块总览</button><button className={view==='stocks'?'selected':''} onClick={()=>setView('stocks')}>成分股行情</button></nav>
    <section className="workspace-v2">{view==='sectors'?<>
      <div className="section-title"><div><h1>板块总览</h1><p>按产业链顺序查看成分股及当日上涨占比</p></div><div className="table-actions"><button onClick={()=>setExpanded(new Set(SECTORS.map(s=>s.id)))}>全部展开</button><button onClick={()=>setExpanded(new Set())}>全部折叠</button></div></div>
      <div className="notice"><span>{dataStatus}</span> · 已展示 {SECTORS.length} 个一级板块、{SECTORS.reduce((n,s)=>n+s.groups.length,0)} 个细分板块，{ALL_TICKERS.length} 只去重股票。{snapshot.asOf&&` 收盘价 ${priceCount}/${ALL_TICKERS.length}，1D 收益 ${dailyCount}/${ALL_TICKERS.length}，250D 收益 ${longCount}/${ALL_TICKERS.length}。`}</div>
      <div className="table-wrap"><table className="sector-table-v2"><thead><tr><th className="sticky-name">交易板块</th><th className="metric">成分股数量</th><th className="metric">上涨占比</th></tr></thead><tbody>{SECTORS.map(s=><FragmentRows key={s.id} sector={s} open={expanded.has(s.id)} toggle={()=>toggle(s.id)} navigate={navigate}/>)}</tbody></table></div>
      <p className="footnote">上涨占比 = 当日上涨股票数 / 当日有有效行情的股票数。一级板块成分股按代码去重；AI 新兴需求按细分主题展示。</p>
    </>:<>
      <div className="section-title"><div><h1>成分股行情</h1><p>按板块查看个股表现</p></div><label className="search-v2"><span>⌕</span><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="搜索代码或公司名称" aria-label="搜索代码或公司名称"/></label></div>
      <div className="sector-tabs" aria-label="一级板块">{SECTORS.map(s=><button key={s.id} onClick={()=>navigate(s)} className={s.id===sector.id?'active':''}>{s.name}</button>)}</div>
      <div className="group-tabs" aria-label="细分板块">{sector.aggregate&&<button onClick={()=>setGroupId('all')} className={groupId==='all'?'active':''}>全部 <small>{uniqueTickers(sector.groups).length}</small></button>}{sector.groups.map(g=><button key={g.id} onClick={()=>setGroupId(g.id)} className={g.id===groupId?'active':''}>{g.name} <small>{g.tickers.length}</small></button>)}</div>
      <div className="scope-strip"><div className="scope-name">{scopeTitle}<small>{tickers.length} 只成分股</small></div><div className="scope-metric"><span>上涨占比</span><b title={breadthTitle(currentScope)}>{breadthLabel(currentScope)}{currentScope.breadthValid!=null&&<small className="breadth-detail"> 有效 {currentScope.breadthValid}/{currentScope.breadthTotal}</small>}</b></div></div>
      <div className="notice"><span>{dataStatus}</span> · 缺失行情显示为 —；收益率按历史收盘价计算。</div>
      {tickers.includes('CYBR') && snapshot.asOf && snapshot.asOf>='2026-02-11' && <div className="notice">CYBR 于 2026 年 2 月被 Palo Alto Networks 收购，原美股已停止交易，因此没有当日行情。</div>}
      <div className="table-wrap"><table className="stocks-v2"><thead><tr><th className="row-number">序号</th><th className="sticky-name"><button onClick={()=>sortBy('ticker')}>股票代码 / 公司名称<span className="sort">{sortSymbol('ticker')}</span></button></th><th>所属细分板块</th><th className="metric"><button onClick={()=>sortBy('marketCap')}>市值 <small>亿美元</small><span className="sort">{sortSymbol('marketCap')}</span></button></th><th className="metric"><button onClick={()=>sortBy('price')}>最新股价 <small>美元</small><span className="sort">{sortSymbol('price')}</span></button></th>{PERIODS.map(p=><th className="metric" key={p}><button onClick={()=>sortBy(p)}>{p}<span className="sort">{sortSymbol(p)}</span></button></th>)}</tr></thead><tbody>{filtered.map((ticker,i)=><tr key={ticker}><td className="row-number">{i+1}</td><td className="sticky-name"><div className="stock-line"><strong>{ticker}</strong><span>{COMPANY_NAMES[ticker]||ticker}</span></div></td><td className="stock-groups">{matchingGroups(sector,ticker).map(g=>g.name).join(' / ')}</td><td className="metric">{quotes[ticker]?.marketCap!=null?(quotes[ticker].marketCap!/1e8).toLocaleString('en-US',{maximumFractionDigits:0}):'—'}</td><td className="metric">{quotes[ticker]?.price!=null?quotes[ticker].price!.toFixed(2):'—'}</td>{PERIODS.map(p=><ReturnCell key={p} value={quotes[ticker]?.returns[p]}/>)}</tr>)}</tbody></table>{!filtered.length&&<div className="empty-message">没有找到匹配的股票，请尝试其他代码或名称。</div>}</div>
      <div className="table-foot"><span>显示 {filtered.length} / {tickers.length} 只股票</span><span>左右滚动查看全部周期</span></div>
    </>}</section><footer className="footer-v2"><span>AI MARKET MONITOR · US EQUITIES</span><span>{dataStatus}</span></footer>
  </div></main>;
}
function FragmentRows({sector,open,toggle,navigate}:{sector:Sector;open:boolean;toggle:()=>void;navigate:(s:Sector,g?:Subsector)=>void}) {return <><SectorHead sector={sector} scope={snapshot.sectors[sector.id]??noScope} open={open} onToggle={toggle} onNavigate={()=>navigate(sector)}/>{open&&sector.groups.map(g=><SectorChild key={g.id} sector={sector} group={g} scope={snapshot.groups[g.id]??noScope} onNavigate={()=>navigate(sector,g)}/>)}</>}
