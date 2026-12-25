"""outage.py NAME BASEPORT TIMEOUT_S OUT.jsonl RUNS   RUNS like 1:30,2:10,2:60 = validators_down:seconds
add "all" as a 6th argument to restart all four validators at the end of the outage (Test 11)"""
import sys,json
from lib import *
from eth_account import Account
name,P,T,out,runs=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],sys.argv[5]; ALL=sys.argv[6:]==['all']
K='0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80'  # public Hardhat test key
acct=Account.from_key(K); A=P+1
def steady():
    end=time.time()+900; streak=0; last=None
    while time.time()<end:
        hs=[height(P+i) for i in (1,2,3,4)]
        ok=None not in hs and max(hs)-min(hs)<=1 and (last is None or max(hs)>last)
        streak=streak+1 if ok else 0; last=None if None in hs else max(hs)
        if streak>=8: return
        time.sleep(3)
    raise SystemExit('never steady')
def pay():
    n=int(rpc(A,'eth_getTransactionCount',[acct.address,'latest']),16)
    s=acct.sign_transaction(dict(to='0x70997970C51812dc3A010C7d01b50e0d17dc79C8',value=100,gas=21000,gasPrice=0,nonce=n,chainId=1337))
    return call(A,'eth_sendRawTransaction',['0x'+bytes(s.raw_transaction).hex()])
for spec in runs.split(','):
    k,d=map(int,spec.split(':')); steady()
    down=[f'{name}-{i}' for i in range(5-k,5)]
    t0=time.time(); docker('kill',*down); tk=time.time(); time.sleep(2 if k==2 else 0)
    h0=height(A); p=pay(); tp=time.time()
    time.sleep(max(0,d-(time.time()-tk))); h1=height(A)
    ts=time.time()
    if ALL: docker('kill',*[f'{name}-{i}' for i in range(1,5-k)]); docker('start',*[f'{name}-{i}' for i in range(1,5)])
    else: docker('start',*down)
    rec=None
    while time.time()-ts<900:
        h=height(A)
        if h and h>h1: rec=time.time(); break
        time.sleep(.2)
    time.sleep(8)
    hx=p.get('result'); rc=rpc(A,'eth_getTransactionReceipt',[hx]) if hx else None
    r=dict(net=name,restarted='all four' if ALL else 'failed only',request_timeout_s=T,validators_down=k,planned_down_s=d,killed_utc=utc(t0),restart_utc=utc(ts),down_s=round(ts-tk,1),height_after_kill=h0,height_at_restart=h1,recovered=bool(rec),restart_to_first_block_s=round(rec-ts,1) if rec else None,payment_submitted=hx or p.get('error'),payment_block=int(rc['blockNumber'],16) if rc else None)
    top=height(A); lo=max(1,(h0 or 1)-3); t=[block_ts(A,n) for n in range(lo,top+1)]
    g=max(range(1,len(t)),key=lambda i:t[i]-t[i-1]); r['longest_block_gap_s']=t[g]-t[g-1]; r['gap_after_block']=lo+g-1
    if rc: r['payment_wait_s']=round(block_ts(A,r['payment_block'])-tp,1)
    open(out,'a').write(json.dumps(r)+'\n'); print(r,flush=True)
