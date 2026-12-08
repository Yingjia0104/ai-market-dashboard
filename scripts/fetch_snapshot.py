#!/usr/bin/env python3
"""Manual-only API collection. Credentials are read from process environment.
Caches contain vendor data and must remain private until licensing is established.
"""
import argparse, datetime as dt, fcntl, hashlib, json, os, re, sys, time
from pathlib import Path
from urllib import error, parse, request

ROOT=Path(__file__).resolve().parents[1]
ASOF=None
RAW=ROOT/'data'/'raw'
REPORTS=ROOT/'data'/'reports'
RAW.mkdir(parents=True,exist_ok=True)
REPORTS.mkdir(parents=True,exist_ok=True)
KEYS={s:os.environ.get(name,'') for s,name in [('massive','MASSIVE_API_KEY'),('fmp','FMP_API_KEY')]}

def redact(value):
    if isinstance(value,dict): return {k:redact(v) for k,v in value.items()}
    if isinstance(value,list): return [redact(v) for v in value]
    if isinstance(value,str):
        for k in KEYS.values():
            if k:value=value.replace(k,'[REDACTED]')
    return value

def cache_usable(body):
    if not isinstance(body,dict): return True
    if body.get('error') or body.get('status') in {'ERROR','NOT_AUTHORIZED'}: return False
    # An empty delayed response can become available later and must be refetched.
    if body.get('status') == 'DELAYED' and not body.get('results'): return False
    return True

def api(source,label,path,params):
    if not KEYS.get(source): raise SystemExit(source.upper()+'_API_KEY is required in the environment')
    if not re.fullmatch(r'[A-Za-z0-9_-]+',KEYS[source]): raise SystemExit('Invalid credential format')
    cache=RAW/source/(label+'.json')
    if cache.exists():
        cached=json.loads(cache.read_text())
        if cache_usable(cached): return cached,False
        cache.unlink()
    # Serialize callers sharing this credential and respect the free-plan request interval.
    limiter=REPORTS/(source+'-limiter.json')
    with limiter.open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX); lock.seek(0)
        # Another concurrent process may have filled the cache while we waited.
        if cache.exists():
            cached=json.loads(cache.read_text())
            if cache_usable(cached): return cached,False
        try: state=json.load(lock)
        except (ValueError,TypeError): state={}
        if state.get('cooldownUntil',0)>time.time():
            raise SystemExit(source+' is in a rate-limit cooldown; stopping')
        if source=='massive':
            wait=max(0,12.5-(time.time()-state.get('last',0))); time.sleep(wait)
        else:
            starts=state.get('starts')
            if starts is None:
                starts=[]
                prior=REPORTS/'requests.jsonl'
                if prior.exists():
                    for line in prior.read_text().splitlines():
                        try:
                            entry=json.loads(line)
                            if entry.get('source')=='fmp':starts.append(dt.datetime.fromisoformat(entry['at']).timestamp())
                        except (ValueError,KeyError): pass
                probe=REPORTS/'probe-report.json'
                if probe.exists() and time.time()-probe.stat().st_mtime<86400:
                    starts.extend([probe.stat().st_mtime]*sum(1 for row in json.loads(probe.read_text()) if row.get('source')=='fmp'))
            state['starts']=[t for t in starts if t>time.time()-86400]
            if len(state['starts'])>=240:raise SystemExit('FMP daily safety limit reached')
            state['starts'].append(time.time())
        state['last']=time.time()
        lock.seek(0);lock.truncate();json.dump(state,lock);lock.flush()
        headers={}
        if source=='massive': headers['Authorization']='Bearer '+KEYS[source]; host='https://api.massive.com'
        else: params={**params,'apikey':KEYS[source]}; host='https://financialmodelingprep.com'
        url=host+path+'?'+parse.urlencode(params)
        start=time.monotonic();status=None;body={};completed=False
        try:
            with request.urlopen(request.Request(url,headers=headers),timeout=30) as response:
                status=response.status;body=json.load(response);completed=True
        except error.HTTPError as ex:
            status=ex.code
            message=ex.read(4096).decode('utf-8',errors='replace')
            try: body=json.loads(message)
            except ValueError: body={'error':message[:500] or 'Empty HTTP error response'}
        except (error.URLError,TimeoutError,ValueError) as ex: body={'error':type(ex).__name__}
        elapsed=round(time.monotonic()-start,3);body=redact(body)
        sample=(body[0] if isinstance(body,list) and body else body.get('results') if isinstance(body,dict) else {})
        if isinstance(sample,list): sample=sample[0] if sample else {}
        rec={'at':dt.datetime.now(dt.timezone.utc).isoformat(),'asOf':ASOF,'source':source,'label':label,'status':status,'seconds':elapsed,'fields':sorted(sample) if isinstance(sample,dict) else [],'error':body.get('error') or body.get('Error Message') if isinstance(body,dict) else None}
        with (REPORTS/'requests.jsonl').open('a') as log: log.write(json.dumps(rec,ensure_ascii=False)+'\n')
        print(json.dumps(rec,ensure_ascii=False),flush=True)
        if completed and status and 200<=status<300 and cache_usable(body):
            cache.parent.mkdir(parents=True,exist_ok=True)
            temp=cache.with_suffix('.tmp');temp.write_text(json.dumps(body,ensure_ascii=False));temp.replace(cache)
        if status==429:
            state['cooldownUntil']=time.time()+(65 if source=='massive' else 86400)
            lock.seek(0);lock.truncate();json.dump(state,lock);lock.flush()
        fcntl.flock(lock,fcntl.LOCK_UN)
    if status==429: raise SystemExit('Rate limit response: stopping without retries')
    return body,True

def universe():
    text=(ROOT/'lib'/'universe.ts').read_text()
    groups=re.findall(r"group\('[^']+','[^']+','([^']+)'\)",text)
    return list(dict.fromkeys(t for group in groups for t in group.split()))

def main():
    global RAW,ASOF
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['grouped','boundary','history','benchmarks','benchmark-reference','capcheck','reference','marketcapcheck','capearlier','fmp-errors','retry-transient','identitycheck','everpure','incremental-probe','staged-reference','index-previous-probe','cap-timing-probe'])
    p.add_argument('--as-of',required=True)
    args=p.parse_args();as_of=dt.date.fromisoformat(args.as_of)
    ASOF=args.as_of
    RAW=RAW/args.as_of
    if args.mode=='cap-timing-probe':
        next_date=(as_of+dt.timedelta(days=1)).isoformat()
        for ticker in ('NVDA','AAOI'):
            api('massive','reference_timing_'+ticker+'_'+next_date,'/v3/reference/tickers/'+ticker,{'date':next_date})
    elif args.mode=='index-previous-probe':
        for ticker in ('I:NDX','I:SOX'):
            api('massive','previous_'+ticker[2:],'/v2/aggs/ticker/'+ticker+'/prev',{'adjusted':'true'})
    elif args.mode=='staged-reference':
        grouped=RAW/'massive'/('grouped_'+args.as_of+'.json')
        if not grouped.exists():raise SystemExit('Collect grouped daily data before staging references.')
        data=json.loads(grouped.read_text())
        if data.get('status') not in {'OK','DELAYED'} or data.get('adjusted') is not True or not data.get('results'):
            raise SystemExit('Grouped data failed validation.')
        available={row.get('T') for row in data['results']}
        for ticker in universe():
            if ticker not in available:continue
            body,_=api('massive','reference_'+ticker,'/v3/reference/tickers/'+ticker,{'date':args.as_of})
            if not isinstance(body,dict) or body.get('status') not in {'OK','DELAYED'} or body.get('results',{}).get('ticker')!=ticker:
                raise SystemExit(ticker+': reference unavailable; retry reuses successful cached responses.')
    elif args.mode=='incremental-probe':
        start=(as_of-dt.timedelta(days=31)).isoformat()
        api('massive','incremental_splits_'+start+'_'+args.as_of,'/stocks/v1/splits',{'execution_date.gte':start,'execution_date.lte':args.as_of,'limit':1000,'sort':'execution_date.asc'})
        api('massive','incremental_benchmark_NDX_'+args.as_of+'_'+args.as_of,'/v2/aggs/ticker/I:NDX/range/1/day/'+args.as_of+'/'+args.as_of,{'adjusted':'true','sort':'asc','limit':5000})
    elif args.mode=='everpure':
        start=as_of-dt.timedelta(days=700)
        api('massive','history_P','/v2/aggs/ticker/P/range/1/day/'+str(start)+'/'+args.as_of,{'adjusted':'true','sort':'asc','limit':5000})
        api('massive','reference_P','/v3/reference/tickers/P',{'date':args.as_of})
        api('massive','historical_reference_PSTG_2026-04-16','/v3/reference/tickers/PSTG',{'date':'2026-04-16'})
        api('massive','splits_P_since_rename','/stocks/v1/splits',{'ticker':'P','execution_date.gte':'2026-04-17','execution_date.lte':args.as_of,'limit':100})
    elif args.mode=='identitycheck':
        api('massive','historical_reference_SPCX_2025-06-02','/v3/reference/tickers/SPCX',{'date':'2025-06-02'})
    elif args.mode=='retry-transient':
        latest={}
        log=REPORTS/'requests.jsonl'
        if log.exists():
            for line in log.read_text().splitlines():
                row=json.loads(line)
                if row.get('source')=='massive' and row.get('asOf','2026-12-04')==args.as_of:latest[row['label']]=row
        for label,row in latest.items():
            if row.get('error') not in {'URLError','TimeoutError'}:continue
            if label.startswith('history_'):
                ticker=label[len('history_'):];start=as_of-dt.timedelta(days=700)
                api('massive',label,'/v2/aggs/ticker/'+ticker+'/range/1/day/'+str(start)+'/'+args.as_of,{'adjusted':'true','sort':'asc','limit':5000})
            elif label.startswith('reference_'):
                ticker=label[len('reference_'):]
                api('massive',label,'/v3/reference/tickers/'+ticker,{'date':args.as_of})
    elif args.mode=='fmp-errors':
        api('fmp','quote_AAOI_error_detail','/stable/quote',{'symbol':'AAOI'})
        api('fmp','historical_cap_NVDA_long_error_detail','/stable/historical-market-capitalization',{'symbol':'NVDA','from':str(as_of-dt.timedelta(days=400)),'to':args.as_of})
    elif args.mode=='grouped':
        api('massive','grouped_'+args.as_of,'/v2/aggs/grouped/locale/us/market/stocks/'+args.as_of,{'adjusted':'true'})
    elif args.mode=='boundary':
        for ticker in ['SKHY','ANT','SPCX']:
            api('massive','reference_'+ticker,'/v3/reference/tickers/'+ticker,{'date':args.as_of})
        for ticker in ['AAOI','AXTI','IESC','POWL','TSEM','SKHY','ANT','SPCX','NVDA','GOOGL','TSM','SNDK']:
            api('fmp','quote_'+ticker,'/stable/quote',{'symbol':ticker})
        for ticker in ['AAOI','TSM','SNDK']:
            api('fmp','historical_cap_'+ticker,'/stable/historical-market-capitalization',{'symbol':ticker,'from':str(as_of-dt.timedelta(days=400)),'to':args.as_of})
    elif args.mode=='benchmark-reference':
        for ticker in ['I:NDX','I:SOX']:
            api('massive','benchmark_reference_'+ticker[2:],'/v3/reference/tickers/'+ticker,{'date':args.as_of})
    elif args.mode=='benchmarks':
        start=as_of-dt.timedelta(days=700)
        for ticker in ['I:NDX','I:SOX']:
            api('massive','benchmark_'+ticker[2:],'/v2/aggs/ticker/'+ticker+'/range/1/day/'+str(start)+'/'+args.as_of,{'adjusted':'true','sort':'asc','limit':5000})
    elif args.mode in {'marketcapcheck','capearlier'}:
        for days in ([1,91] if args.mode=='marketcapcheck' else [91]):
            past=(as_of-dt.timedelta(days=days)).isoformat()
            api('massive','historical_reference_NVDA_'+past,'/v3/reference/tickers/NVDA',{'date':past})
        if args.mode=='marketcapcheck': api('fmp','historical_cap_NVDA_60d','/stable/historical-market-capitalization',{'symbol':'NVDA','from':str(as_of-dt.timedelta(days=60)),'to':args.as_of})
    elif args.mode in {'capcheck','reference'}:
        tickers=['AMD','TSM','SNDK','GOOGL'] if args.mode=='capcheck' else universe()
        for ticker in tickers:
            api('massive','reference_'+ticker,'/v3/reference/tickers/'+ticker,{'date':args.as_of})
        if args.mode=='capcheck':
            api('fmp','historical_cap_NVDA_long','/stable/historical-market-capitalization',{'symbol':'NVDA','from':str(as_of-dt.timedelta(days=400)),'to':args.as_of})
    else:
        start=as_of-dt.timedelta(days=700)
        for ticker in universe():
            api('massive','history_'+ticker,'/v2/aggs/ticker/'+ticker+'/range/1/day/'+str(start)+'/'+args.as_of,{'adjusted':'true','sort':'asc','limit':5000})
if __name__=='__main__': main()
