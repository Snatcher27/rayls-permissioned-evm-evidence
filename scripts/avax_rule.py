"""Extra: the allowlist inside chain rules. usage: avax_rule.py CHAIN_ID LOOSEN_AT_UNIX
Before LOOSEN_AT all four validators hold the same rule file. After it, node D's own upgrade file switches the list off."""
import sys,json,time,urllib.request
from eth_account import Account
CH,T=sys.argv[1],int(sys.argv[2]); BANK='ABCD'
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(i,m,p=[]):
    r=urllib.request.Request(f'http://127.0.0.1:{19650+i*10}/ext/bc/{CH}/rpc',json.dumps(dict(jsonrpc='2.0',id=1,method=m,params=p)).encode(),{'content-type':'application/json'})
    return json.load(op.open(r,timeout=5))
def q(i,m,p=[]):
    try: return call(i,m,p).get('result')
    except Exception: return None
li=Account.from_key('0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80'); un=Account.from_key('0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d') # public Hardhat keys
end=time.time()+60
while time.time()<end and not all(q(i,'eth_blockNumber') for i in (1,2,3,4)): time.sleep(1)
utc=lambda t=None:time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(t))
def send(ac,i,wait=12):
    n=int(q(1,'eth_getTransactionCount',[ac.address,'latest']),16)
    s=ac.sign_transaction(dict(to='0x000000000000000000000000000000000000dEaD',value=1,gas=21000,gasPrice=60*10**9,nonce=n,chainId=88002)); a=call(i,'eth_sendRawTransaction',['0x'+bytes(s.raw_transaction).hex()])
    if 'error' in a: return dict(refused=a['error']['message'])
    h=a['result']; e=time.time()+wait
    while time.time()<e and not all(q(k,'eth_getTransactionReceipt',[h]) for k in (1,2,3,4)[:3 if time.time()>T else 4]): time.sleep(.3)
    return dict(tx=h,receipt_on={BANK[k-1]:bool(q(k,'eth_getTransactionReceipt',[h])) for k in (1,2,3,4)})
hs=lambda:{BANK[i-1]:int(q(i,'eth_blockNumber') or '0x0',16) for i in (1,2,3,4)}
out=dict(utc=utc(),client=q(1,'web3_clientVersion'),chain=CH,d_loosens_at=utc(T),steps=[])
def step(n,v): out['steps'].append(dict(utc=utc(),step=n,heights=hs(),**v)); print(out['steps'][-1],flush=True); json.dump(out,open('../data/avalanche-rule.json','w'),indent=1)
step('same rules: listed via A',send(li,1)); step('same rules: unlisted via A',send(un,1)); step('same rules: unlisted via D',send(un,4))
time.sleep(max(0,T+3-time.time()))
for k in range(3): step(f'D has its own rules: listed via A #{k+1}',send(li,1,15))
step('D has its own rules: unlisted via A',send(un,1)); step('D has its own rules: unlisted via D',send(un,4)); step('D has its own rules: listed via D',send(li,4,15))
