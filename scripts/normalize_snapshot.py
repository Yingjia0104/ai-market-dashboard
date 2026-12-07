#!/usr/bin/env python3
"""Normalize cached data only; never performs network requests."""
import argparse,datetime as dt,json,re
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data/raw'
NORM=ROOT/'data/normalized'
REPORTS=ROOT/'data/reports'
ET=ZoneInfo('America/New_York')

def load(path,default):
    return json.loads(path.read_text()) if path.exists() else default
def session(timestamp):
    t=dt.datetime.fromtimestamp(timestamp/1000,ET)
    # Massive's daily bars switched to the prior evening's 21:00 ET on 2026-12-07.
    d=t.date()+dt.timedelta(days=1) if t.date()>=dt.date(2026,12,6) and t.hour>=21 else t.date()
    return d.isoformat()
def universe():
    groups=re.findall(r"group\('[^']+','[^']+','([^']+)'\)",(ROOT/'lib/universe.ts').read_text())
    return list(dict.fromkeys(t for group in groups for t in group.split()))
def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,ensure_ascii=False,indent=2))

def everpure_history(points, old_response, old_ref, new_ref, splits):
    """Join the verified PSTG security to P only at its announced ticker change."""
    change='2026-04-17'
    points={day:point for day,point in points.items() if day>=change}
    if (old_response.get('ticker')!='PSTG' or old_response.get('adjusted') is not True
        or old_response.get('next_url') or old_ref.get('ticker')!='PSTG' or new_ref.get('ticker')!='P'
        or any(not old_ref.get(k) or old_ref.get(k)!=new_ref.get(k) for k in ('cik','share_class_figi'))
        or splits.get('status')!='OK' or not isinstance(splits.get('results'),list) or splits.get('next_url') or splits['results']):
        return points,False
    for row in old_response.get('results',[]):
        day=session(row['t'])
        if day<change:
            if day in points:raise ValueError('duplicate PSTG session')
            points[day]={'date':day,'close':row.get('c'),'marketCap':None}
    return points,True

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--as-of',required=True);a=ap.parse_args()
    date=dt.date.fromisoformat(a.as_of).isoformat();tickers=universe();raw=RAW/date
    grouped=load(raw/'massive'/('grouped_'+date+'.json'),{}).get('results',[])
    latest={x.get('T'):x for x in grouped}
    index_reference=load(raw/'massive'/'benchmark_NDX.json',{})
    valid_index=index_reference.get('ticker')=='I:NDX' and not index_reference.get('next_url') and bool(index_reference.get('results'))
    if valid_index:
        reference=index_reference['results'];calendar_label='Massive 纳斯达克 100 日线（排除周末记录）'
    else:
        fallback=load(raw/'massive'/'history_NVDA.json',{})
        if fallback.get('ticker')!='NVDA' or fallback.get('next_url') or fallback.get('adjusted') is not True:
            raise SystemExit('No verified source for the trading-session calendar')
        reference=fallback.get('results',[]);calendar_label='Massive NVDA 日线（临时参考）'
    index_days={session(x['t']) for x in reference if session(x['t'])<=date}
    excluded_weekends=sorted(day for day in index_days if dt.date.fromisoformat(day).weekday()>=5)
    sessions=sorted(day for day in index_days if dt.date.fromisoformat(day).weekday()<5)
    if not sessions or sessions[-1]!=date: raise SystemExit('Calendar source has no bar for the requested as-of session')
    # Cross-check the relevant calendar span against several long-established stocks.
    checks=[load(raw/'massive'/('history_'+t+'.json'),{}) for t in ['NVDA','AMD','MSFT']]
    if all(x.get('adjusted') is True and x.get('results') and not x.get('next_url') for x in checks):
        observed={session(row['t']) for x in checks for row in x['results'] if dt.date.fromisoformat(session(row['t'])).weekday()<5}
        start=sessions[max(0,len(sessions)-251)]
        window={day for day in sessions if day>=start}
        disagreements=sorted((window-observed)|({day for day in observed if start<=day<=date}-window))
        if disagreements:raise SystemExit('Trading-session calendar disagreement: '+', '.join(disagreements))
    histories={};mismatches=[];available_caps=[];missing_prices=[];full_history=[];short_history=[];cap_issues={};history_issues={};before_listing={}
    for ticker in tickers+['I:NDX','I:SOX']:
        file=('benchmark_'+ticker[2:]) if ticker.startswith('I:') else ('history_'+ticker)
        response=load(raw/'massive'/(file+'.json'),{})
        rows=response.get('results',[])
        if rows and (response.get('ticker')!=ticker or response.get('next_url') or (ticker in tickers and response.get('adjusted') is not True)):
            history_issues[ticker]='代码、拆股调整标志或分页信息未通过检查';rows=[]
        points={}
        for row in rows:
            day=session(row['t'])
            if day<=date:
                if day in points: raise SystemExit('duplicate day in '+ticker)
                points[day]={'date':day,'close':row.get('c'),'marketCap':None}
        if ticker in tickers:
            grouped_close=latest.get(ticker,{}).get('c')
            if grouped_close is None: missing_prices.append(ticker)
            if grouped_close is not None:
                if date in points and abs(points[date]['close']-grouped_close)>0.0001*max(1,abs(grouped_close)):
                    mismatches.append(ticker);points[date]['close']=None
                elif date not in points: points[date]={'date':date,'close':grouped_close,'marketCap':None}
            ref=load(raw/'massive'/('reference_'+ticker+'.json'),{}).get('results',{})
            if not ref and ticker=='NVDA':ref=load(raw/'massive'/'details_NVDA.json',{}).get('results',{})
            if ref and ref.get('ticker')!=ticker:
                history_issues[ticker]='证券资料返回的代码不一致';ref={}
            if ticker=='P':
                old=load(raw/'massive'/'history_PSTG.json',{})
                old_ref=load(raw/'massive'/'historical_reference_PSTG_2026-04-16.json',{}).get('results',{})
                splits=load(raw/'massive'/'splits_P_since_rename.json',{})
                points,joined=everpure_history(points,old,old_ref,ref,splits)
                if not joined:history_issues[ticker]='PSTG 证券身份或代码变更后拆股情况尚未确认，未拼接旧代码价格'
            # A reused symbol or a replacement security may have older, unrelated bars.
            # The supplier's as-of listing date applies to the current security.
            listed=ref.get('list_date')
            if isinstance(listed,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',listed):
                excluded=sum(1 for day in points if day<listed)
                if excluded:before_listing[ticker]={'listDate':listed,'excludedBars':excluded}
                points={day:point for day,point in points.items() if day>=listed}
            cap=ref.get('market_cap');shares=ref.get('weighted_shares_outstanding')
            if grouped_close is None:cap_issues[ticker]='无当日批量收盘价，无法核对'
            elif ticker in mismatches:cap_issues[ticker]='批量行情与历史收盘价不一致'
            elif not ref:cap_issues[ticker]='当日证券资料缺失'
            elif not isinstance(cap,(int,float)) or cap<=0:cap_issues[ticker]='供应商未返回有效市值'
            elif not isinstance(shares,(int,float)) or shares<=0:cap_issues[ticker]='供应商未返回有效股数，无法核对'
            if grouped_close is not None and date in points and points[date]['close'] and isinstance(cap,(int,float)) and cap>0 and isinstance(shares,(int,float)) and shares>0:
                implied=cap/shares
                if abs(implied-points[date]['close'])/points[date]['close']<0.005:
                    points[date]['marketCap']=cap;available_caps.append(ticker)
                else:cap_issues[ticker]='市值、股数和收盘价不一致'
            present=sum(1 for day in sessions[-251:] if day in points and points[day]['close'] is not None)
            (full_history if len(sessions)>=251 and present==251 else short_history).append({'ticker':ticker,'sessions':present})
        histories[ticker]=sorted(points.values(),key=lambda p:p['date'])
    normalized={'asOf':date,'source':'Massive','generatedAt':dt.datetime.now(dt.timezone.utc).isoformat(),'sessions':sessions,'histories':histories}
    save(NORM/'massive'/(date+'.json'),normalized)
    fmp={'quotes':{},'historicalMarketCaps':{},'shareFloats':{}}
    for p in (raw/'fmp').glob('*.json'):
        rows=load(p,[])
        if not isinstance(rows,list):continue
        if p.stem.startswith('quote_'):
            for x in rows:
                symbol=x.get('symbol')
                if symbol:fmp['quotes'][symbol]={'price':x.get('price'),'marketCap':x.get('marketCap'),'timestamp':x.get('timestamp')}
        elif p.stem.startswith('historical_cap_'):
            for x in rows:
                symbol=x.get('symbol')
                if symbol:fmp['historicalMarketCaps'].setdefault(symbol,[]).append({'date':x.get('date'),'marketCap':x.get('marketCap')})
        elif p.stem.startswith('shares_float_'):
            for x in rows:
                symbol=x.get('symbol')
                if symbol:fmp['shareFloats'].setdefault(symbol,[]).append({'date':x.get('date'),'outstandingShares':x.get('outstandingShares'),'floatShares':x.get('floatShares')})
    save(NORM/'fmp'/(date+'.json'),{'asOf':date,'source':'FMP',**fmp})
    save(ROOT/'data/calculated/fmp'/(date+'.json'),{'asOf':date,'source':'FMP','quoteSamples':len(fmp['quotes']),'historicalMarketCapSymbols':len(fmp['historicalMarketCaps']),'returns':{},'note':'样本验证阶段；未取得成套价格历史，未计算收益或指数。'})
    report={'asOf':date,'calendar':calendar_label,'excludedWeekendSessions':excluded_weekends,'universe':len(tickers),'groupedPriceCount':len(tickers)-len(missing_prices),'missingGroupedPrices':missing_prices,'full251Count':len(full_history),'shortOrMissingHistory':short_history,'historyIssues':history_issues,'beforeListingBars':before_listing,'priceDiscrepancies':mismatches,'validatedCurrentCapCount':len(available_caps),'validatedCurrentCapTickers':available_caps,'currentCapIssues':cap_issues}
    save(REPORTS/('coverage_'+date+'.json'),report)
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
