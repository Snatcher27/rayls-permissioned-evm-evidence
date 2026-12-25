"""Test 7. Prividium Core in front of one Besu dev node. usage: prividium_core.py API_URL NODE_PORT"""
import sys,json,time,urllib.request,urllib.error
from eth_account import Account
from eth_account.messages import encode_defunct
from lib import utc,rpc as node
import os
DATA=os.environ.get('DATA','../data/prividium-core.json')
API,NP=sys.argv[1],int(sys.argv[2]); op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def http(path,body=None,tok=None,method=None):
    h={'content-type':'application/json'}; h.update({'authorization':'Bearer '+tok} if tok else {})
    r=urllib.request.Request(API+path,json.dumps(body).encode() if body is not None else None,h,method=method)
    try:
        with op.open(r,timeout=8) as x: return x.status,json.load(x)
    except urllib.error.HTTPError as e:
        t=e.read().decode(); 
        try: t=json.loads(t)
        except Exception: pass
        return e.code,t
    except Exception as e: return None,type(e).__name__
# public Hardhat/Besu dev test keys
ADMIN=Account.from_key('0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80')
from eth_utils import keccak
# Prividium Core refuses wallets whose keys are publicly known, so A and B use throwaway keys derived from a label. Test only.
A=Account.from_key(keccak(text='rayls-permissioned-evm-evidence throwaway bank A')); B=Account.from_key(keccak(text='rayls-permissioned-evm-evidence throwaway bank B'))
def login(ac):
    c,m=http('/api/siwe-messages',dict(address=ac.address,domain='localhost:3001')); 
    if c!=200: return c,m
    s='0x'+bytes(ac.sign_message(encode_defunct(text=m['msg'])).signature).hex()
    c,t=http('/api/auth/login/crypto-native',dict(message=m['msg'],signature=s,nonceToken=m['nonceToken'])); return c,t
def rpc(tok,m,p): 
    c,b=http('/rpc',dict(jsonrpc='2.0',id=1,method=m,params=p),tok); return dict(http=c,**({k:b[k] for k in ('result','error') if k in b} if isinstance(b,dict) else dict(body=b)))
def tx(ac,to,v,data='0x',gas=21000):
    n=int(node(NP,'eth_getTransactionCount',[ac.address,'latest']),16); d=dict(to=to,value=v,gas=gas,gasPrice=0,nonce=n,chainId=1337)
    if data!='0x': d['data']=data
    return '0x'+bytes(ac.sign_transaction(d).raw_transaction).hex()
out=dict(utc=utc(),node=node(NP,'web3_clientVersion'),steps=[])
if sys.argv[3]=='outage': out=json.load(open(DATA))
def step(n,**k): out['steps'].append(dict(utc=utc(),step=n,**k)); json.dump(out,open(DATA,'w'),indent=1); print(n,json.dumps(k)[:330],flush=True)
if __name__=='__main__':
    phase=sys.argv[3]
    if phase=='setup':
        c,t=login(ADMIN); at=t['token']; c,roles=http('/api/roles',tok=at); print(c,json.dumps(roles)[:400])
        uid=[r['id'] if 'id' in r else r['roleName'] for r in roles.get('items',roles) if r.get('roleName',r.get('name'))=='user']
        for n,x in (('Bank A',A),('Bank B',B)): c,r=http('/api/users',dict(displayName=n,wallets=[x.address],roles=uid),at); print(n,c,json.dumps(r)[:200])
        for x in (A,B):
            raw=tx(ADMIN,x.address,10**18); print('fund',node(NP,'eth_sendRawTransaction',[raw])); time.sleep(6)
        print('logins',login(A)[0],login(B)[0]); sys.exit()
    C='0x000000000000000000000000000000000000bEEF'
    ta,tb=login(A)[1]['token'],login(B)[1]['token']; tad=login(ADMIN)[1]['token']
    if phase=='run':
        r=rpc(ta,'eth_sendRawTransaction',[tx(A,C,4321)]); step('A sends its own payment',**r); h=r.get('result'); time.sleep(6)
        step('control: the node itself has it, without the access layer',found=bool(node(NP,'eth_getTransactionByHash',[h])),mined=bool(node(NP,'eth_getTransactionReceipt',[h])))
        for who,t in (('A',ta),('B',tb),('no login',None),('admin',tad)):
            x=rpc(t,'eth_getTransactionByHash',[h]); step(f'{who} asks for the payment',http=x['http'],found=bool(x.get('result')),error=x.get('error'))
            x=rpc(t,'eth_getBalance',[A.address,'latest']); step(f"{who} asks for A's balance",http=x['http'],answered='result' in x,error=x.get('error'))
            x=rpc(t,'eth_getTransactionCount',[A.address,'latest']); step(f"{who} asks for A's payment count",http=x['http'],answered='result' in x,value=x.get('result'),error=x.get('error'))
        x=rpc(tb,'eth_getBlockByNumber',[node(NP,'eth_getTransactionReceipt',[h])['blockNumber'],True]); b=x.get('result') or {}; step('B asks for the block that holds it, with full transactions',http=x['http'],transactions_shown=len(b.get('transactions',[])),contains_payment=h in json.dumps(b),error=x.get('error'))
        step("B submits a payment signed by A",**rpc(tb,'eth_sendRawTransaction',[tx(A,C,1)]))
        step("no login: submits a payment signed by A",**rpc(None,'eth_sendRawTransaction',[tx(A,C,1)]))
    if phase=='outage':  # argv[4] = command that starts the API, argv[5] = container of the node behind it, argv[6] = pid file
        import subprocess; h0=int(node(NP,'eth_blockNumber'),16)
        subprocess.run(['kill',open(sys.argv[6]).read().strip()],check=True); time.sleep(2)
        x=rpc(ta,'eth_getBalance',[A.address,'latest']); y=rpc(ta,'eth_sendRawTransaction',[tx(A,C,5)]); time.sleep(6)
        step('access API stopped',A_can_read='result' in x,A_can_send='result' in y,A_error=x.get('body'),chain_still_makes_blocks=int(node(NP,'eth_blockNumber'),16)>h0)
        subprocess.Popen(sys.argv[4],shell=True,start_new_session=True); s=time.time()
        while http('/health')[0]!=200 and time.time()-s<60: time.sleep(.5)
        x=rpc(ta,'eth_getBalance',[A.address,'latest']); y=rpc(ta,'eth_sendRawTransaction',[tx(A,C,6)]); step('access API started again, same login token',seconds=round(time.time()-s,1),A_can_read='result' in x,A_can_send='result' in y)
        time.sleep(5); raw=tx(A,C,7); subprocess.run(['docker','stop','-t','2',sys.argv[5]],capture_output=True)
        x=rpc(ta,'eth_getBalance',[A.address,'latest']); y=rpc(ta,'eth_sendRawTransaction',[raw]); step('the one node behind the API stopped',A_can_read='result' in x,A_can_send='result' in y,A_error=x.get('error') or x.get('body'))
        subprocess.run(['docker','start',sys.argv[5]],capture_output=True)
