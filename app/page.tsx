'use client';
import { useEffect, useMemo, useState } from 'react';
import { ALL_TICKERS, COMPANY_ALIASES, COMPANY_NAMES, CORE_TICKERS, matchingGroups, SECTORS, uniqueTickers, type Sector, type Subsector } from '../lib/universe';
import { heat, percent, PERIODS } from '../lib/format';
import { emptyProvider, type Period, type Quote } from '../lib/provider';
import { sortTickers, type Sort } from '../lib/sort';

type View='sectors'|'stocks';
function ReturnCell({value,muted=false}:{value?:number|null;muted?:boolean}) {return <td className={'metric '+(muted?'muted':'')}><span className="heat" style={heat(value)}>{percent(value)}</span></td>}
function Summary({title,subtitle}:{title:string;subtitle:string}) {return <div className="index-item"><div><strong>{title}</strong><small>{subtitle}</small></div><div className="index-numbers"><span>1D <b>—</b></span><span>YTD <b>—</b></span></div></div>}
function SectorHead({sector,open,onToggle,onNavigate}:{sector:Sector;open:boolean;onToggle:()=>void;onNavigate:()=>void}) {return <tr className="sector-parent"><td className="sticky-name"><div className="sector-name"><button className="expand-btn" onClick={onToggle} aria-label={`${open?'收起':'展开'}${sector.name}`} aria-expanded={open}>{open?'▾':'▸'}</button><button className="name-button" onClick={onNavigate}>{sector.name}</button>{!sector.aggregate&&<span className="no-index">仅主题分类</span>}</div></td>{PERIODS.map(p=><ReturnCell key={p} muted/>)}<td className="metric muted">—</td></tr>}
function SectorChild({sector,group,onNavigate}:{sector:Sector;group:Subsector;onNavigate:()=>void}) {return <tr className="sector-child"><td className="sticky-name"><div className="subsector-name"><span className="sub-line"/><button className="name-button" onClick={onNavigate}>{group.name}</button><span className="group-count">{group.tickers.length}</span></div></td>{PERIODS.map(p=><ReturnCell key={p} />)}<td className="metric muted">—</td></tr>}
export default function Home(){
  const [view,setView]=useState<View>('sectors');
  const [theme,setTheme]=useState<'light'|'dark'>('light');
  const [expanded,setExpanded]=useState<Set<string>>(()=>new Set(SECTORS.map(s=>s.id)));
  const [sectorId,setSectorId]=useState(SECTORS[0].id);
  const [groupId,setGroupId]=useState('all');
  const [query,setQuery]=useState('');
  const [sort,setSort]=useState<Sort>({key:'marketCap',asc:false});
  const [quotes,setQuotes]=useState<Record<string,Quote>>({});
  useEffect(()=>{let active=true;emptyProvider.getQuotes(ALL_TICKERS).then(values=>{if(active)setQuotes(Object.fromEntries(values.map(q=>[q.ticker,q])))}).catch(()=>{if(active)setQuotes({})});return()=>{active=false}},[]);
  const sector=SECTORS.find(s=>s.id===sectorId)!;
  const selectedGroup=sector.groups.find(g=>g.id===groupId);
  const tickers=useMemo(()=>selectedGroup?selectedGroup.tickers:uniqueTickers(sector.groups),[sector,selectedGroup]);
  const filtered=useMemo(()=>sortTickers(tickers.filter(t=>`${t} ${COMPANY_NAMES[t]||''} ${COMPANY_ALIASES[t]||''}`.toLowerCase().includes(query.trim().toLowerCase())),sort,quotes),[tickers,query,sort,quotes]);
  function navigate(s:Sector,g?:Subsector){setSectorId(s.id);setGroupId(g?.id ?? (s.aggregate?'all':s.groups[0].id));setQuery('');setView('stocks')}
  function toggle(id:string){setExpanded(old=>{const x=new Set(old);x.has(id)?x.delete(id):x.add(id);return x})}
  function sortBy(key:string){setSort(old=>({key,asc:old.key===key?!old.asc:key==='ticker'}))}
  const sortSymbol=(key:string)=>sort.key===key?(sort.asc?' ▲':' ▼'):' ⇅';
  const scopeTitle=selectedGroup?.name ?? `${sector.name} · 全部`;
  return <main className={`app ${theme}`}><div className="shell">
    <header className="topbar-v2"><div className="brand-v2"><span className="brand-mark-small">✳</span><strong>AI Market Monitor</strong><span className="brand-sep"/> <span>美股 AI 产业链</span></div><div className="top-right"><span><i className="status-dot"/>行情待接入</span><span className="updated">美东时间 · 更新于 —</span><button className="theme-toggle" onClick={()=>setTheme(theme==='light'?'dark':'light')} aria-label={theme==='light'?'切换深色模式':'切换浅色模式'}>{theme==='light'?'☾':'☼'}</button></div></header>
    <section className="index-strip" aria-label="指数概览"><Summary title="AI 核心综合指数" subtitle="AI CORE INDEX"/><Summary title="NASDAQ 100" subtitle="纳斯达克 100"/><Summary title="SOX" subtitle="费城半导体指数"/></section>
    <nav className="main-tabs" aria-label="页面导航"><button className={view==='sectors'?'selected':''} onClick={()=>setView('sectors')}>板块总览</button><button className={view==='stocks'?'selected':''} onClick={()=>setView('stocks')}>成分股行情</button></nav>
    <section className="workspace-v2">{view==='sectors'?<>
      <div className="section-title"><div><h1>板块总览</h1><p>按产业链顺序查看各板块表现</p></div><div className="table-actions"><button onClick={()=>setExpanded(new Set(SECTORS.map(s=>s.id)))}>全部展开</button><button onClick={()=>setExpanded(new Set())}>全部折叠</button></div></div>
      <div className="notice"><span>行情数据尚未接入</span> · 已展示 {SECTORS.length} 个一级板块、{SECTORS.reduce((n,s)=>n+s.groups.length,0)} 个细分板块，{ALL_TICKERS.length} 只去重股票。</div>
      <div className="table-wrap"><table className="sector-table-v2"><thead><tr><th className="sticky-name">交易板块</th>{PERIODS.map(p=><th className="metric" key={p}>{p}</th>)}<th className="metric">上涨占比</th></tr></thead><tbody>{SECTORS.map(s=><FragmentRows key={s.id} sector={s} open={expanded.has(s.id)} toggle={()=>toggle(s.id)} navigate={navigate}/>)}</tbody></table></div>
      <div className="table-foot"><div className="legend"><span>跌幅</span><i className="legend-green-deep"/><i className="legend-green"/><i className="legend-neutral"/><i className="legend-red"/><i className="legend-red-deep"/><span>涨幅</span></div><span>市值加权 · 红涨绿跌</span></div>
      <p className="footnote">AI 核心综合指数包含 AI 硬件、算力与模型、软件及物理基建，合计 {CORE_TICKERS.length} 只去重股票；AI 新兴需求按细分主题展示。</p>
    </>:<>
      <div className="section-title"><div><h1>成分股行情</h1><p>按板块查看个股表现</p></div><label className="search-v2"><span>⌕</span><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="搜索代码或公司名称" aria-label="搜索代码或公司名称"/></label></div>
      <div className="sector-tabs" aria-label="一级板块">{SECTORS.map(s=><button key={s.id} onClick={()=>navigate(s)} className={s.id===sector.id?'active':''}>{s.name}</button>)}</div>
      <div className="group-tabs" aria-label="细分板块">{sector.aggregate&&<button onClick={()=>setGroupId('all')} className={groupId==='all'?'active':''}>全部 <small>{uniqueTickers(sector.groups).length}</small></button>}{sector.groups.map(g=><button key={g.id} onClick={()=>setGroupId(g.id)} className={g.id===groupId?'active':''}>{g.name} <small>{g.tickers.length}</small></button>)}</div>
      <div className="scope-strip"><div className="scope-name">{scopeTitle}<small>{tickers.length} 只成分股</small></div><div className="scope-metric"><span>当日收益率</span><b>—</b></div><div className="scope-metric"><span>20日收益率</span><b>—</b></div><div className="scope-metric"><span>上涨占比</span><b>—</b></div></div>
      <div className="notice"><span>行情数据尚未接入</span> · 股价、市值与涨跌幅将在数据源接入后显示。</div>
      <div className="table-wrap"><table className="stocks-v2"><thead><tr><th className="row-number">序号</th><th className="sticky-name"><button onClick={()=>sortBy('ticker')}>股票代码 / 公司名称<span className="sort">{sortSymbol('ticker')}</span></button></th><th>所属细分板块</th><th className="metric"><button onClick={()=>sortBy('marketCap')}>市值 <small>亿美元</small><span className="sort">{sortSymbol('marketCap')}</span></button></th><th className="metric"><button onClick={()=>sortBy('price')}>最新股价 <small>美元</small><span className="sort">{sortSymbol('price')}</span></button></th>{PERIODS.map(p=><th className="metric" key={p}><button onClick={()=>sortBy(p)}>{p}<span className="sort">{sortSymbol(p)}</span></button></th>)}</tr></thead><tbody>{filtered.map((ticker,i)=><tr key={ticker}><td className="row-number">{i+1}</td><td className="sticky-name"><div className="stock-line"><strong>{ticker}</strong><span>{COMPANY_NAMES[ticker]||ticker}</span></div></td><td className="stock-groups">{matchingGroups(sector,ticker).map(g=>g.name).join(' / ')}</td><td className="metric">{quotes[ticker]?.marketCap!=null?(quotes[ticker].marketCap!/1e8).toLocaleString('en-US',{maximumFractionDigits:2}):'—'}</td><td className="metric">{quotes[ticker]?.price!=null?quotes[ticker].price!.toFixed(2):'—'}</td>{PERIODS.map(p=><ReturnCell key={p} value={quotes[ticker]?.returns[p]}/>)}</tr>)}</tbody></table>{!filtered.length&&<div className="empty-message">没有找到匹配的股票，请尝试其他代码或名称。</div>}</div>
      <div className="table-foot"><span>显示 {filtered.length} / {tickers.length} 只股票</span><span>左右滚动查看全部周期</span></div>
    </>}</section><footer className="footer-v2"><span>AI MARKET MONITOR · US EQUITIES</span><span>行情待接入 · 美东时间</span></footer>
  </div></main>;
}
function FragmentRows({sector,open,toggle,navigate}:{sector:Sector;open:boolean;toggle:()=>void;navigate:(s:Sector,g?:Subsector)=>void}) {return <><SectorHead sector={sector} open={open} onToggle={toggle} onNavigate={()=>navigate(sector)}/>{open&&sector.groups.map(g=><SectorChild key={g.id} sector={sector} group={g} onNavigate={()=>navigate(sector,g)}/>)}</>}
