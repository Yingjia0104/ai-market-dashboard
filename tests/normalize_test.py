import contextlib, datetime as dt, importlib.util, io, json, sys, tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

project=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('normalize',project/'scripts/normalize_snapshot.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
et=ZoneInfo('America/New_York')
def ts(year,month,day,hour=0):
    return int(dt.datetime(year,month,day,hour,tzinfo=et).timestamp()*1000)
assert module.session(ts(2026,12,4))=='2026-12-04'
assert module.session(ts(2026,12,6,21))=='2026-12-07'
assert module.session(ts(2026,12,5,21))=='2026-12-05'

old={'ticker':'PSTG','adjusted':True,'results':[{'t':ts(2026,4,16),'c':67.8}]}
oldref={'ticker':'PSTG','cik':'123','share_class_figi':'figi'}
newref={'ticker':'P','cik':'123','share_class_figi':'figi'}
new={'2026-04-17':{'date':'2026-04-17','close':66.97,'marketCap':None},'2026-04-16':{'date':'2026-04-16','close':999,'marketCap':None}}
merged,joined=module.everpure_history(new,old,oldref,newref,{'status':'OK','results':[]})
assert joined and merged['2026-04-16']['close']==67.8 and merged['2026-04-17']['close']==66.97
unmatched,joined=module.everpure_history(new,old,oldref,{**newref,'cik':'different'},{'status':'OK','results':[]})
assert not joined and '2026-04-16' not in unmatched
unmatched,joined=module.everpure_history(new,old,oldref,newref,{'status':'OK','results':[{'execution_date':'2026-08-01'}]})
assert not joined and '2026-04-16' not in unmatched

with tempfile.TemporaryDirectory() as temp:
    root=Path(temp);module.ROOT=root;module.RAW=root/'raw';module.NORM=root/'normalized';module.REPORTS=root/'reports'
    module.universe=lambda:['NVDA']
    def save(name,value):
        p=module.RAW/'2026-12-07'/'massive'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value))
    save('grouped_2026-12-07.json',{'results':[{'T':'NVDA','c':100}]})
    save('benchmark_NDX.json',{'ticker':'I:NDX','results':[{'t':ts(2026,12,4),'c':100},{'t':ts(2026,12,5),'c':100},{'t':ts(2026,12,6,21),'c':101}]})
    save('history_NVDA.json',{'ticker':'NVDA','adjusted':True,'results':[{'t':ts(2026,12,4),'c':90},{'t':ts(2026,12,6,21),'c':100}]})
    save('reference_NVDA.json',{'results':{'ticker':'NVDA','market_cap':1000,'weighted_shares_outstanding':10}})
    (module.RAW/'2026-12-07'/'fmp').mkdir(parents=True)
    sys.argv=['normalize_snapshot.py','--as-of','2026-12-07']
    with contextlib.redirect_stdout(io.StringIO()):module.main()
    result=json.loads((module.NORM/'massive/2026-12-07.json').read_text())
    report=json.loads((module.REPORTS/'coverage_2026-12-07.json').read_text())
    assert result['sessions']==['2026-12-04','2026-12-07']
    assert result['histories']['NVDA'][-1]['marketCap']==1000
    assert report['excludedWeekendSessions']==['2026-12-05']
    save('reference_NVDA.json',{'results':{'ticker':'NVDA','market_cap':900,'weighted_shares_outstanding':10}})
    with contextlib.redirect_stdout(io.StringIO()):module.main()
    result=json.loads((module.NORM/'massive/2026-12-07.json').read_text())
    assert result['histories']['NVDA'][-1]['marketCap'] is None
    save('reference_NVDA.json',{'results':{'ticker':'NVDA','market_cap':1000,'weighted_shares_outstanding':10,'list_date':'2026-12-07'}})
    with contextlib.redirect_stdout(io.StringIO()):module.main()
    result=json.loads((module.NORM/'massive/2026-12-07.json').read_text())
    assert [p['date'] for p in result['histories']['NVDA']]==['2026-12-07']
    report=json.loads((module.REPORTS/'coverage_2026-12-07.json').read_text())
    assert report['beforeListingBars']['NVDA']['excludedBars']==1
    for ticker in ['AMD','MSFT']:
        save('history_'+ticker+'.json',{'ticker':ticker,'adjusted':True,'results':[{'t':ts(2026,12,4),'c':90},{'t':ts(2026,12,6,21),'c':100}]})
    save('benchmark_NDX.json',{'ticker':'I:NDX','results':[{'t':ts(2026,12,3),'c':99},{'t':ts(2026,12,4),'c':100},{'t':ts(2026,12,6,21),'c':101}]})
    try:
        with contextlib.redirect_stdout(io.StringIO()):module.main()
    except SystemExit as exc:assert 'calendar disagreement' in str(exc)
    else:raise AssertionError('a conflicting trading calendar must be rejected')
print('OK: market sessions, weekend exclusion and market-cap consistency')
