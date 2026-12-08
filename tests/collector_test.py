import contextlib, importlib.util, io, json, os, tempfile
from pathlib import Path
from urllib.error import HTTPError

os.environ['MASSIVE_API_KEY']='dummy_massive_key'
os.environ['FMP_API_KEY']='dummy_fmp_key'
project=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('collector',project/'scripts/fetch_snapshot.py')
collector=importlib.util.module_from_spec(spec);spec.loader.exec_module(collector)
assert not collector.cache_usable({'status':'DELAYED','queryCount':0})
assert collector.cache_usable({'status':'DELAYED','results':[{'c':123}]})
assert not collector.cache_usable({'status':'ERROR'})
class Response(io.BytesIO):
    status=200
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
with tempfile.TemporaryDirectory() as temp:
    collector.RAW=Path(temp)/'raw';collector.REPORTS=Path(temp)/'reports';collector.REPORTS.mkdir()
    calls=[]
    def good(req,timeout):
        calls.append(1)
        return Response(json.dumps({'results':[{'value':'dummy_fmp_key'}]}).encode())
    collector.request.urlopen=good
    with contextlib.redirect_stdout(io.StringIO()):
        first,requested=collector.api('fmp','sample','/sample',{})
        second,cached=collector.api('fmp','sample','/sample',{})
    assert requested and not cached and len(calls)==1
    assert first['results'][0]['value']=='[REDACTED]' and first==second
    def limited(req,timeout):
        calls.append(1)
        raise HTTPError('https://example.invalid',429,'limited',{},io.BytesIO(b'limited'))
    collector.request.urlopen=limited
    with contextlib.redirect_stdout(io.StringIO()):
        try:collector.api('fmp','limited','/sample',{})
        except SystemExit:pass
        else:raise AssertionError('429 must stop the collector')
        try:collector.api('fmp','next','/sample',{})
        except SystemExit:pass
        else:raise AssertionError('cooldown must stop other calls')
    assert len(calls)==2
print('OK: response cache, redaction and shared rate-limit cooldown')
