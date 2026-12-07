#!/usr/bin/env python3
"""Summarize local request records and data coverage; performs no API requests."""
import argparse,collections,datetime as dt,json,statistics
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1]
REPORTS=ROOT/'data/reports'
def load(p,default): return json.loads(p.read_text()) if p.exists() else default
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--as-of',required=True);args=parser.parse_args()
    date=dt.date.fromisoformat(args.as_of).isoformat();raw=ROOT/'data/raw'/date
    coverage=load(REPORTS/('coverage_'+date+'.json'),{})
    if not coverage:raise SystemExit('Run normalize_snapshot.py first')
    records=[]
    if date=='2026-12-04':
        for row in load(REPORTS/'probe-report.json',[]):
            records.append({'source':row['source'],'label':row['name'],'status':row.get('status'),'seconds':row.get('elapsedSeconds'),'error':row.get('error')})
    log=REPORTS/'requests.jsonl'
    if log.exists():
        records.extend(row for row in (json.loads(line) for line in log.read_text().splitlines()) if row.get('asOf', '2026-12-04')==date)
    lines=['# AI 行情看板｜静态快照拉取报告','',f'生成时间：{dt.datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M")}（北京时间）  ',f'行情日期：{date}（美国东部交易日收盘）','',
        '## 覆盖与数据质量','',f'- 股票池：{coverage["universe"]} 只去重代码；最新收盘价 {coverage["groupedPriceCount"]} 只（覆盖 {coverage["groupedPriceCount"] / coverage["universe"] * 100:.1f}%）。',f'- 最近 251 个交易日价格完整：{coverage["full251Count"]} / {coverage["universe"]} 只（{coverage["full251Count"] / coverage["universe"] * 100:.1f}%）；上市时间不足或当日缺少行情的代码会影响该比率。',f'- 当日市值通过供应商内部价格和股数一致性检查：{coverage["validatedCurrentCapCount"]} / {coverage["universe"]} 只（{coverage["validatedCurrentCapCount"] / coverage["universe"] * 100:.1f}%）。此检查不等同于对实际股数的独立审计。',f'- 未获得当日批量行情：{", ".join(coverage["missingGroupedPrices"]) or "无"}。',f'- 历史行情与当日批量收盘价不一致：{", ".join(coverage["priceDiscrepancies"]) or "无"}。',f'- 交易日以 {coverage["calendar"]} 为参考；排除供应商基准序列中周末日期：{", ".join(coverage["excludedWeekendSessions"]) or "无"}。','',
        '## 接口调用与响应','', '下列次数为本次快照记录的请求尝试，包括失败和超时；无 HTTP 状态的请求是否到达供应商无法确认。部分本地网络隔离导致的尝试未能接触供应商。成功缓存被复用时不新增请求。','']
    for vendor in ['massive','fmp']:
        data=[x for x in records if x.get('source')==vendor];ok=[x for x in data if x.get('status')==200 and not x.get('error')];bad=[x for x in data if x not in ok];times=[x['seconds'] for x in data if isinstance(x.get('seconds'),(int,float))]
        codes=collections.Counter(str(x.get('status') or '无 HTTP 状态') for x in data)
        distribution='，'.join(f'{code}：{n} 次' for code,n in sorted(codes.items()))
        lines.append(f'- **{vendor.upper()}**：{len(data)} 次请求，成功 {len(ok)} 次，失败或响应不完整 {len(bad)} 次；HTTP 状态：{distribution}。'+(f'响应耗时中位数 {statistics.median(times):.2f} 秒，范围 {min(times):.2f}–{max(times):.2f} 秒。' if times else ''))
    lines+=['','## 数据源样本结论','','- Massive：全市场当日日线、个股拆股调整日线、证券资料和 Nasdaq 100 / SOX 日线均有成功响应。当日日线含代码、开高低收、成交量、时间戳；证券资料含 market_cap、weighted_shares_outstanding、上市日期和证券类型。市值是供应商以其股数口径计算的值；样本核验仅证明数据间一致，股数与公司行为仍需持续核验。','- Massive 历史市值样本：NVDA 的两个交易日样本中，市值除以供应商股数与当日收盘价一致。[供应商文档](https://massive.com/docs/rest/stocks/tickers/ticker-overview)说明某些申报信息按报告期匹配，历史回测是否存在事后信息仍需确认；当前没有批量逐日市值数据。','- FMP：NVDA、GOOGL、TSM 报价样本成功；NVDA 十天历史市值与一条股本样本成功，字段包括 marketCap、outstandingShares、floatShares 和日期。股本样本标注为 2026-12-06，不能当作 2026-12-04 的历史股本。多只边界股票报价以及更长历史市值样本返回 HTTP 402；复测错误信息显示当前套餐限制了 AAOI 的 symbol 参数和 NVDA 长区间的 from 参数。FMP 本次未作为页面行情来源，也未开展全股票批量历史市值请求。','- 按用户最新要求，页面不计算或展示自建综合及板块加权收益率；板块上涨占比仍以当日有效个股行情计算。','- 页面为手动生成的静态快照；刷新、排序、筛选不调用供应商接口。未启用定时任务或自动故障切换。','',
        '## FMP 报价样本','', '| 代码 | 测试结果 |','| --- | --- |']
    # Insert diagnostics before the FMP sample table.
    marker=lines.index('## FMP 报价样本')
    normalized=load(ROOT/'data/normalized/massive'/(date+'.json'),{})
    details=['## 当日无行情的代码','']
    for missing in coverage['missingGroupedPrices']:
        history=normalized.get('histories',{}).get(missing,[])
        last=history[-1]['date'] if history else '尚无可用日线'
        attempts=[r for r in records if r.get('source')=='massive' and r.get('label')=='reference_'+missing]
        ref_status=f"；证券资料查询 HTTP {attempts[-1].get('status')}" if attempts and attempts[-1].get('status') else ''
        if missing=='CYBR':
            details.append(f'- CYBR：当日批量行情缺失；最近可用日线日期为 {last}{ref_status}。Palo Alto Networks 于 2026-02-11 完成收购，纳斯达克公告确认原股票最后交易日为 2026-02-10。')
        else:
            details.append(f'- {missing}：当日批量行情缺失；最近可用日线日期为 {last}{ref_status}。具体原因待核验。')
    if not coverage['missingGroupedPrices']:details.append('- 无。')
    lines[marker:marker]=details+['']
    calculated=load(ROOT/'data/calculated/massive'/(date+'.json'),{})
    if calculated and calculated.get('generatedAt')==normalized.get('generatedAt'):
        results=['## 各周期收益率覆盖','', '| 周期 | 有效股票数 |','| --- | ---: |']
        for period in ['1D','5D','10D','20D','60D','120D','250D','YTD']:
            count=sum(1 for q in calculated.get('quotes',{}).values() if q.get('returns',{}).get(period) is not None)
            results.append(f'| {period} | {count} / {coverage["universe"]} |')
        lines[marker:marker]=results+['']
    benchmark_details=['## 基准指数代码','', '| 指数 | 供应商代码 | 供应商返回名称 | 来源 |','| --- | --- | --- | --- |']
    for benchmark in ['NDX','SOX']:
        item=load(raw/'massive'/('benchmark_reference_'+benchmark+'.json'),{}).get('results',{})
        benchmark_details.append(f'| {benchmark} | {item.get("ticker") or "未确认"} | {item.get("name") or "未确认"} | {item.get("source_feed") or "未返回"} |')
    lines[marker:marker]=benchmark_details+['']
    for ticker in ['AAOI','AXTI','IESC','POWL','TSEM','SKHY','ANT','SPCX','NVDA','GOOGL','TSM','SNDK']:
        result=load(raw/'fmp'/('quote_'+ticker+'.json'),[])
        attempts=[r for r in records if r.get('source')=='fmp' and r.get('label')=='quote_'+ticker]
        status='成功' if result else ('HTTP '+str(attempts[-1].get('status')) if attempts else '未记录')
        lines.append(f'| {ticker} | {status} |')
    lines+=['','## 边界代码身份检查','', '| 代码 | Massive 返回的证券名称 | 上市日期 |','| --- | --- | --- |']
    for ticker in ['SKHY','ANT','SPCX']:
        ref=load(raw/'massive'/('reference_'+ticker+'.json'),{}).get('results',{})
        lines.append(f'| {ticker} | {ref.get("name") or "未确认"} | {ref.get("list_date") or "未返回"} |')
    lines+=['','## 已确认股票代码变更','','- 原 PSTG 已于 2026-04-17 更名为 P（Everpure）。已核对新旧代码的 CIK 与 share-class FIGI 一致，且更名后至快照日未查到拆股，按更名前后日期拼接拆股调整日线；股票池仍保留同一家公司。','']
    lines+=['','## 双来源市值交叉检查','', '差异按 FMP 市值 / Massive 市值 − 1 计算，仅用于提示口径差异。','', '| 代码 | 相对差异 |','| --- | ---: |']
    for ticker in ['NVDA','GOOGL','TSM']:
        fmp=load(raw/'fmp'/('quote_'+ticker+'.json'),[])
        massive=load(raw/'massive'/('reference_'+ticker+'.json'),{}).get('results',{})
        if not massive and ticker=='NVDA':massive=load(raw/'massive'/'details_NVDA.json',{}).get('results',{})
        a=fmp[0].get('marketCap') if fmp else None;b=massive.get('market_cap')
        stamp=fmp[0].get('timestamp') if fmp else None
        quote_date=dt.datetime.fromtimestamp(stamp,ZoneInfo('America/New_York')).date().isoformat() if isinstance(stamp,(int,float)) else None
        gap=f'{(a/b-1)*100:+.3f}%' if quote_date==date and isinstance(a,(int,float)) and isinstance(b,(int,float)) and b>0 else '日期或数据不匹配'
        lines.append(f'| {ticker} | {gap} |')
    lines+=['','## 失败或不完整的请求','', '| 来源与项目 | 状态 | 原因或后续处理 |','| --- | --- | --- |']
    failed=[x for x in records if x.get('status')!=200 or x.get('error')]
    for row in failed:
        status=str(row.get('status') or '无响应')
        if row.get('status')==402:reason='当前套餐或查询参数限制'
        elif row.get('status')==404:reason='资源未找到；代码状态待核验'
        elif row.get('status')==429:reason='触发限流，采集暂停'
        elif row.get('error')=='TimeoutError':reason='响应读取超时'
        elif row.get('error')=='URLError':reason='网络连接失败或超时'
        else:reason='响应不完整，详见本地请求记录'
        label=row.get('label','');source=row.get('source','')
        recovered=any(later.get('label')==label and later.get('source')==source and later.get('status')==200 and not later.get('error') for later in records[records.index(row)+1:])
        if recovered:reason+='；后续重试成功'
        lines.append(f'| {source.upper()} · {label} | {status} | {reason} |')
    if not failed:lines.append('| 无 | — | — |')
    lines+=['','## 251 个交易日覆盖不足或仍待采集的股票','', '| 代码 | 最近 251 个交易日中有效天数 | 供应商列示上市日期 |','| --- | ---: | --- |']
    for item in coverage['shortOrMissingHistory']:
        ticker=item['ticker'];ref=load(raw/'massive'/('reference_'+ticker+'.json'),{}).get('results',{})
        if not ref and ticker=='NVDA':ref=load(raw/'massive'/'details_NVDA.json',{}).get('results',{})
        lines.append(f'| {ticker} | {item["sessions"]} | {ref.get("list_date") or "待核验"} |')
    if not coverage['shortOrMissingHistory']:lines.append('| 无 | — | — |')
    if coverage.get('historyIssues'):
        lines+=['','## 历史序列质量异常','', '| 代码 | 问题 |','| --- | --- |']
        for ticker,reason in coverage['historyIssues'].items():lines.append(f'| {ticker} | {reason} |')
    if coverage.get('beforeListingBars'):
        lines+=['','## 上市前历史记录','', '以下记录早于供应商列示的当前证券上市日期，已从收益计算中排除；历史代码归属仍待核验。','', '| 代码 | 当前证券上市日期 | 排除的日线数 |','| --- | --- | ---: |']
        for ticker,info in coverage['beforeListingBars'].items():lines.append(f'| {ticker} | {info["listDate"]} | {info["excludedBars"]} |')
        old_spcx=load(raw/'massive'/'historical_reference_SPCX_2025-06-02.json',{}).get('results',{})
        if old_spcx.get('name'):
            lines+=['',f'- SPCX 于 2025-06-02 对应 {old_spcx["name"]}（{old_spcx.get("type") or "类型未返回"}）；快照日对应 SpaceX 普通股。供应商历史证券资料显示同一代码在两个日期对应不同证券。']
    lines+=['','## 当日市值缺失或未通过一致性检查','', '| 代码 | 原因 |','| --- | --- |']
    for ticker,reason in coverage.get('currentCapIssues',{}).items():lines.append(f'| {ticker} | {reason} |')
    if not coverage.get('currentCapIssues'):lines.append('| 无 | — |')
    lines+=['','## 剩余核验','','- CYBR 已确认完成收购并停止交易，保留研究分类、显示缺失行情；后续股票池调整由用户决定。','- 继续核验个股资料及公司行为，特别是跨市场证券的市值和 ADR 口径。','- 用户已确认取得看板指数计算及公开网站展示授权；具体合同条款未由本工具独立核验。最终主备关系仍待数据验收。','',
        '说明：原始响应、标准化数据与计算结果按供应商分目录保存在本地；密钥和原始缓存不进入公开 Git。']
    target=REPORTS/('拉取报告_'+date+'.md');target.write_text('\n'.join(lines)+'\n');print(target)
if __name__=='__main__':main()
