import json,urllib.request,time,subprocess
_op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(port,m,p=[],timeout=3):
    r=urllib.request.Request(f'http://127.0.0.1:{port}',json.dumps(dict(jsonrpc='2.0',id=1,method=m,params=p)).encode(),{'content-type':'application/json'})
    return json.load(_op.open(r,timeout=timeout))
def rpc(port,m,p=[]):
    try: return call(port,m,p).get('result')
    except Exception: return None
def height(port):
    x=rpc(port,'eth_blockNumber'); return int(x,16) if x else None
def block_ts(port,n): return int(rpc(port,'eth_getBlockByNumber',[hex(n),False])['timestamp'],16)
def docker(*a): return subprocess.run(['docker',*a],capture_output=True,text=True)
def utc(t=None): return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(t))
