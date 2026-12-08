#!/usr/bin/env python3
"""Manually collect one trading session using a retained, verified Massive snapshot.

No deployment or scheduling. Provider responses are cached by fetch_snapshot.api.
The saved daily vendor market caps are observations, not verified point-in-time weights.
"""
import argparse
import copy
import datetime as dt
import json
import math
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import fetch_snapshot as collector
from normalize_snapshot import session, universe

ROOT = Path(__file__).resolve().parents[1]
ET = ZoneInfo('America/New_York')
INACTIVE = {'CYBR': '2026-02-11'}  # Nasdaq: acquired; last trading day 2026-02-10.


def valid_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0


def cap_matches_close(ref, price):
    cap, shares = ref.get('market_cap'), ref.get('weighted_shares_outstanding')
    return (valid_number(price) and valid_number(cap) and valid_number(shares)
            and abs(cap / shares / price - 1) < .005)


def validate_response(body, label):
    if not isinstance(body, dict) or body.get('status') not in {'OK','DELAYED'} or body.get('next_url'):
        raise ValueError(f'{label}: response failed validation or requires pagination')
    if not isinstance(body.get('results'), list):
        raise ValueError(f'{label}: missing results array')
    return body['results']


def event_key(event):
    return '|'.join(str(event.get(k,'')) for k in ('ticker','execution_date','split_from','split_to'))


def apply_update(base, asof, prices, refs, benchmarks, actions, tickers, generated_at, baseline_refs=None):
    """Pure transformation; failures leave the prior snapshot untouched."""
    previous = base['asOf']
    sessions = list(base['sessions'])
    if base.get('source') != 'Massive' or not sessions or sessions[-1] != previous or asof <= previous:
        raise ValueError('Invalid base snapshot or session order')
    if len(set(sessions)) != len(sessions) or sessions != sorted(sessions):
        raise ValueError('Base calendar is not sorted and unique')
    if set(tickers) - set(base['histories']):
        raise ValueError('A new ticker needs an initial verified history before incrementing')
    missing = [t for t in tickers if t not in prices and not (t in INACTIVE and asof >= INACTIVE[t])]
    if missing:
        raise ValueError('Missing active-stock prices: '+', '.join(missing))
    if any(t not in benchmarks or not valid_number(benchmarks[t]) for t in ('I:NDX','I:SOX')):
        raise ValueError('A benchmark closing price is missing')
    histories = copy.deepcopy(base['histories'])
    tracked = set(tickers)
    events = [a for a in actions if a.get('ticker') in tracked and a.get('execution_date','') <= asof]
    for event in events:
        day = event.get('execution_date')
        if not isinstance(day,str): raise ValueError('Split missing execution date')
        dt.date.fromisoformat(day)
        if not valid_number(event.get('split_from')) or not valid_number(event.get('split_to')):
            raise ValueError('Split is missing a valid ratio')
    prior = base.get('incremental', {}).get('observedSplitEvents')
    if prior is not None:
        known = set(prior)
        late = [a for a in events if a['execution_date'] <= previous and event_key(a) not in known]
        if late:
            raise ValueError('Previously unseen historical split requires manual review: '+', '.join(a['ticker'] for a in late))
    adjusted = []
    for event in events:
        if previous < event['execution_date'] <= asof:
            ticker=event['ticker'];factor=event['split_from']/event['split_to']
            for point in histories[ticker]:
                if point['date'] < event['execution_date'] and valid_number(point.get('close')):
                    point['close'] *= factor
            adjusted.append({'ticker':ticker,'date':event['execution_date'],'factor':factor})
    cap_issues = []
    old_ids = base.get('incremental', {}).get('securityIdentifiers', baseline_refs or {})
    security_ids = dict(old_ids)
    for ticker in tickers:
        if ticker not in prices: continue
        price = prices[ticker]
        if not valid_number(price): raise ValueError(f'{ticker}: invalid closing price')
        ref = refs.get(ticker, {})
        if ref.get('ticker') != ticker:
            raise ValueError(f'{ticker}: missing or mismatched security reference')
        before = old_ids.get(ticker, {})
        identifiers = {k:ref.get(k) for k in ('cik','share_class_figi','composite_figi') if ref.get(k)}
        comparable = [k for k in identifiers if before.get(k)]
        was_priced = any(p.get('date')==previous and valid_number(p.get('close')) for p in histories[ticker])
        if was_priced and (not comparable or any(before[k]!=identifiers[k] for k in comparable)):
            raise ValueError(f'{ticker}: security identity changed or cannot be verified')
        if not identifiers:raise ValueError(f'{ticker}: security identifiers unavailable')
        security_ids[ticker]=identifiers
        cap, shares = ref.get('market_cap'), ref.get('weighted_shares_outstanding')
        market_cap = None
        if cap_matches_close(ref,price):
            market_cap = cap
        else:
            cap_issues.append(ticker)
        if any(p['date'] >= asof for p in histories[ticker]):
            raise ValueError(f'{ticker}: base history overlaps target date')
        histories[ticker].append({'date':asof,'close':price,'marketCap':market_cap})
    for ticker,price in benchmarks.items():
        if ticker not in histories:raise ValueError(f'{ticker}: base history missing')
        if any(p['date'] >= asof for p in histories[ticker]):raise ValueError(f'{ticker}: overlapping benchmark date')
        histories[ticker].append({'date':asof,'close':price,'marketCap':None})
    observed = sorted(set(prior or []) | {event_key(a) for a in events})
    result = {'asOf':asof,'source':'Massive','generatedAt':generated_at,
              'sessions':sessions+[asof], 'histories':histories,
              'incremental':{'baseDate':previous,'observedSplitEvents':observed,
                  'securityIdentifiers':security_ids,
                  'splitBaselineNote':'First run records recent splits already reflected in base; older late corrections need periodic audit.',
                  'marketCapProvenance':'Vendor-reported dated market cap; no point-in-time filing verification; do not assume backtest-ready.',
                  'adjustedForNewSplits':adjusted,'missingMarketCaps':cap_issues}}
    return result


def fetch(source,label,path,params):
    body,_ = collector.api(source,label,path,params)
    return body


def main():
    parser=argparse.ArgumentParser(description='Manually collect one completed trading session; no deployment.')
    parser.add_argument('--as-of',required=True,help='Completed US trading date, YYYY-MM-DD')
    parser.add_argument('--base',help='Prior retained normalized snapshot date')
    args=parser.parse_args()
    date=dt.date.fromisoformat(args.as_of);asof=date.isoformat()
    if dt.datetime.now(ET) < dt.datetime.combine(date+dt.timedelta(days=1),dt.time(0,0),ET):
        raise SystemExit('Massive Basic index daily data is expected after midnight ET; stock data can be staged after 20:15 ET.')
    folder=ROOT/'data/normalized/massive'
    candidates=sorted(p for p in folder.glob('????-??-??.json') if p.stem<asof)
    if args.base:
        base_path=folder/(dt.date.fromisoformat(args.base).isoformat()+'.json')
    elif candidates:base_path=candidates[-1]
    else:raise SystemExit('A prior normalized Massive snapshot is required.')
    base=json.loads(base_path.read_text()); previous=base.get('asOf')
    if previous != base_path.stem:raise SystemExit('Base snapshot date does not match filename.')
    baseline_refs={}
    if 'securityIdentifiers' not in base.get('incremental',{}):
        for ticker in universe():
            path=ROOT/'data/raw'/previous/'massive'/('reference_'+ticker+'.json')
            if path.exists():
                ref=json.loads(path.read_text()).get('results',{})
                baseline_refs[ticker]={k:ref.get(k) for k in ('cik','share_class_figi','composite_figi') if ref.get(k)}
    target=folder/(asof+'.json')
    if target.exists():
        prior=json.loads(target.read_text()).get('incremental',{})
        if prior.get('baseDate') != previous:
            raise SystemExit('Target snapshot already exists with a different origin; refusing overwrite.')
    collector.ASOF=asof;collector.RAW=ROOT/'data/raw'/asof
    next_day=(dt.date.fromisoformat(previous)+dt.timedelta(days=1)).isoformat()
    day=dt.date.fromisoformat(next_day)
    weekdays=[]
    while day<=date:
        if day.weekday()<5:weekdays.append(day.isoformat())
        day+=dt.timedelta(days=1)
    benchmarks={}; new_sessions=None
    for name in ('NDX','SOX'):
        ticker='I:'+name
        # When there is exactly one intervening weekday, the official previous-day
        # endpoint confirms the session without relying on range endpoint timing.
        if weekdays==[asof]:
            body=fetch('massive','previous_'+name,'/v2/aggs/ticker/'+ticker+'/prev',{'adjusted':'true'})
        else:
            body=fetch('massive','incremental_benchmark_'+name+'_'+next_day+'_'+asof,'/v2/aggs/ticker/'+ticker+'/range/1/day/'+next_day+'/'+asof,{'adjusted':'true','sort':'asc','limit':5000})
        rows=validate_response(body,ticker)
        if body.get('ticker') != ticker:raise SystemExit(ticker+': incorrect ticker')
        days={}
        for row in rows:
            day=session(row['t'])
            if previous < day <= asof and dt.date.fromisoformat(day).weekday()<5:
                if day in days:raise SystemExit(ticker+': duplicate date')
                days[day]=row.get('c')
        if new_sessions is None:new_sessions=sorted(days)
        if sorted(days)!=[asof] or new_sessions!=[asof]:
            raise SystemExit('Expected exactly one new trading day; run missed sessions in order, or verify holiday/benchmark data.')
        benchmarks[ticker]=days[asof]
    group=fetch('massive','grouped_'+asof,'/v2/aggs/grouped/locale/us/market/stocks/'+asof,{'adjusted':'true'})
    rows=validate_response(group,'grouped')
    if group.get('adjusted') is not True or not rows:raise SystemExit('Grouped data is empty or not split-adjusted.')
    prices={}
    for row in rows:
        symbol=row.get('T')
        if symbol in prices:raise SystemExit('Duplicate symbol in grouped data.')
        if symbol and session(row['t'])==asof:prices[symbol]=row.get('c')
    tickers=universe()
    missing=[t for t in tickers if t not in prices and not (t in INACTIVE and asof>=INACTIVE[t])]
    if missing:raise SystemExit('Missing active-stock prices: '+', '.join(missing))
    start=(dt.date.fromisoformat(previous)-dt.timedelta(days=30)).isoformat()
    splitdata=fetch('massive','incremental_splits_'+start+'_'+asof,'/stocks/v1/splits',{'execution_date.gte':start,'execution_date.lte':asof,'limit':1000,'sort':'execution_date.asc'})
    actions=validate_response(splitdata,'splits')
    refs={}
    for ticker in tickers:
        if ticker not in prices:continue
        # Preserve stale successful responses for audit, then refresh on a later run.
        cache=collector.RAW/'massive'/('reference_'+ticker+'.json')
        if cache.exists():
            cached=json.loads(cache.read_text()).get('results',{})
            if not cap_matches_close(cached,prices[ticker]):
                archive=collector.RAW/'massive'/'superseded';archive.mkdir(parents=True,exist_ok=True)
                stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
                cache.replace(archive/(cache.stem+'_'+stamp+'.json'))
        data=fetch('massive','reference_'+ticker,'/v3/reference/tickers/'+ticker,{'date':asof})
        if not isinstance(data,dict) or data.get('status') not in {'OK','DELAYED'} or not isinstance(data.get('results'),dict):
            raise SystemExit(ticker+': reference unavailable; retry reuses successful cached responses.')
        refs[ticker]=data['results']
        if not cap_matches_close(refs[ticker],prices[ticker]):
            raise SystemExit(ticker+': vendor market cap does not match target closing price; keeping the previous published snapshot.')
    now=dt.datetime.now(dt.timezone.utc).isoformat()
    try: result=apply_update(base,asof,prices,refs,benchmarks,actions,tickers,now,baseline_refs)
    except ValueError as exc:raise SystemExit(str(exc)) from exc
    folder.mkdir(parents=True,exist_ok=True)
    temp=target.with_suffix('.tmp');temp.write_text(json.dumps(result,ensure_ascii=False,indent=2));temp.replace(target)
    report=ROOT/'data/reports'/('incremental_'+asof+'.json')
    report.parent.mkdir(parents=True,exist_ok=True)
    report.write_text(json.dumps({'asOf':asof,'base':previous,'stockPrices':sum(t in prices for t in tickers),
        'total':len(tickers),'inactive':[t for t in tickers if t not in prices],
        **result['incremental']},ensure_ascii=False,indent=2))
    print(f'Normalized {asof}; missing verified market caps: {len(result["incremental"]["missingMarketCaps"])}.')
    print('Vendor market caps are retained as observations; historical weight validity is not yet verified.')
    subprocess.run(['npm','run','snapshot:calculate','--',asof],cwd=ROOT,check=True)
    print('Static data generated locally. No deployment or scheduled updates were started.')

if __name__=='__main__':main()
