import contextlib,copy,datetime as dt,importlib.util,io,json,os,sys,tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

os.environ['MASSIVE_API_KEY']='test_massive_key'
os.environ.pop('FMP_API_KEY',None)
project=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project/'scripts'))
spec=importlib.util.spec_from_file_location('incremental',project/'scripts/incremental_snapshot.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
et=ZoneInfo('America/New_York')
def ts(s):return int(dt.datetime.fromisoformat(s).replace(tzinfo=et).timestamp()*1000)
assert m.validate_response({'status':'DELAYED','results':[{'c':100}]},'test') == [{'c':100}]
base={'asOf':'2026-12-03','source':'Massive','generatedAt':'x','sessions':['2026-12-02','2026-12-03'],
      'incremental':{'securityIdentifiers':{'A':{'cik':'123'} }},
      'histories':{'A':[{'date':'2026-12-02','close':100,'marketCap':1000},{'date':'2026-12-03','close':110,'marketCap':1100}],
                   'I:NDX':[{'date':'2026-12-02','close':99,'marketCap':None},{'date':'2026-12-03','close':100,'marketCap':None}],
                   'I:SOX':[{'date':'2026-12-02','close':199,'marketCap':None},{'date':'2026-12-03','close':200,'marketCap':None}]}}
refs={'A':{'ticker':'A','market_cap':600,'weighted_shares_outstanding':10,'cik':'123'}}
assert m.cap_matches_close(refs['A'],60)
assert not m.cap_matches_close(refs['A'],50)
bench={'I:NDX':101,'I:SOX':201}
action={'ticker':'A','execution_date':'2026-12-04','split_from':1,'split_to':2}
updated=m.apply_update(base,'2026-12-04',{'A':60},refs,bench,[action],['A'],'now')
assert updated['histories']['A'][0]['close']==50 and updated['histories']['A'][1]['close']==55
assert updated['histories']['A'][1]['marketCap']==1100 and updated['histories']['A'][-1]['marketCap']==600
assert base['histories']['A'][0]['close']==100
assert updated['incremental']['marketCapProvenance'].startswith('Vendor-reported')
try:m.apply_update(base,'2026-12-04',{},refs,bench,[],['A'],'now')
except ValueError as e:assert 'Missing active-stock' in str(e)
else:raise AssertionError('Missing prices must fail')
try:m.apply_update(base,'2026-12-04',{'A':60},{'A':{**refs['A'],'cik':'different'}},bench,[],['A'],'now')
except ValueError as e:assert 'identity changed' in str(e)
else:raise AssertionError('Reused ticker must be reviewed')
changed=copy.deepcopy(updated);changed['incremental']['observedSplitEvents']=[]
try:m.apply_update(changed,'2026-12-07',{'A':61},refs,bench,[action],['A'],'now')
except ValueError as e:assert 'historical split' in str(e)
else:raise AssertionError('Late split must be reviewed')
with tempfile.TemporaryDirectory() as td:
    m.ROOT=Path(td);m.collector.REPORTS=m.ROOT/'data/reports';m.collector.REPORTS.mkdir(parents=True)
    folder=m.ROOT/'data/normalized/massive';folder.mkdir(parents=True)
    (folder/'2026-12-03.json').write_text(json.dumps(base))
    m.universe=lambda:['A']
    calls=[]
    def fake(source,label,path,params):
        calls.append(label)
        if label.startswith('previous_'):
            t='I:'+label.split('_')[1];return {'status':'OK','ticker':t,'results':[{'t':ts('2026-12-04'),'c':bench[t]}]}
        if label.startswith('grouped_'):return {'status':'OK','adjusted':True,'results':[{'T':'A','t':ts('2026-12-04'),'c':60}]}
        if label.startswith('incremental_splits_'):return {'status':'OK','results':[action]}
        if label=='reference_A':return {'status':'OK','results':refs['A']}
        raise AssertionError(label)
    m.fetch=fake
    commands=[];m.subprocess.run=lambda *a,**kw:commands.append((a,kw))
    sys.argv=['incremental_snapshot.py','--as-of','2026-12-04']
    with contextlib.redirect_stdout(io.StringIO()):m.main()
    result=json.loads((folder/'2026-12-04.json').read_text())
    assert result['sessions']==['2026-12-02','2026-12-03','2026-12-04']
    assert result['histories']['A'][1]['close']==55 and result['histories']['A'][-1]['marketCap']==600
    assert len(calls)==5 and len(commands)==1
    with contextlib.redirect_stdout(io.StringIO()):m.main()
    result2=json.loads((folder/'2026-12-04.json').read_text())
    assert result2['histories']==result['histories']
    assert len(result2['histories']['A'])==3
    def stale(source,label,path,params):
        result=fake(source,label,path,params)
        if label=='reference_A':result={'status':'OK','results':{**refs['A'],'market_cap':500}}
        return result
    m.fetch=stale
    try:
        with contextlib.redirect_stdout(io.StringIO()):m.main()
    except SystemExit as e:assert 'market cap does not match' in str(e)
    else:raise AssertionError('Stale market caps must prevent publication')
    assert json.loads((folder/'2026-12-04.json').read_text())['histories']==result['histories']
    (folder/'2026-12-04.json').unlink()
    earlier=copy.deepcopy(base);earlier['asOf']='2026-12-01'
    (folder/'2026-12-01.json').write_text(json.dumps(earlier))
    def gap(source,label,path,params):
        if label.startswith('incremental_benchmark_NDX_'):
            return {'status':'OK','ticker':'I:NDX','results':[{'t':ts('2026-12-02'),'c':101},{'t':ts('2026-12-04'),'c':102}]}
        raise AssertionError('No further calls expected after a missing session')
    m.fetch=gap;sys.argv=['incremental_snapshot.py','--base','2026-12-01','--as-of','2026-12-04']
    try:
        with contextlib.redirect_stdout(io.StringIO()):m.main()
    except SystemExit as e:assert 'exactly one new trading day' in str(e)
    else:raise AssertionError('A skipped session must stop the update')
    assert not (folder/'2026-12-04.json').exists()
print('OK: incremental sessions, splitting, cap provenance, failures and idempotent replay')
