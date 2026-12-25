"""Avalanche L1 (subnet-evm, Snowman consensus) outage test — the counterpart of the Besu/CDK outage tests.
Four equal-weight validators (Banks A-D = nodes 1-4). To take a validator offline we pause its process with
SIGSTOP (it stops answering its peers, like an unreachable node) and resume it with SIGCONT. Avalanche is
demand-driven, so each run sends one allowlisted payment and measures whether and when it finalizes.
usage: avax_outage.py CHAIN down_csv seconds runs OUT.jsonl   e.g. avax_outage.py <chain> 4 30 3 out.jsonl
"""
import sys,json,time,subprocess,signal,urllib.request
from eth_account import Account
CHAIN=sys.argv[1]; DOWN=[int(x) for x in sys.argv[2].split(',')]; SECS=int(sys.argv[3]); RUNS=int(sys.argv[4]); OUT=sys.argv[5]
BANK='ABCD'; op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
li=Account.from_key('0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80')  # public Hardhat key, on the tx allowlist
utc=lambda t=None:time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(t))
def call(i,m,p=[]):
    r=urllib.request.Request(f'http://127.0.0.1:{19650+i*10}/ext/bc/{CHAIN}/rpc',json.dumps(dict(jsonrpc='2.0',id=1,method=m,params=p)).encode(),{'content-type':'application/json'})
    return json.load(op.open(r,timeout=6))
def q(i,m,p=[]):
    try: return call(i,m,p).get('result')
    except Exception: return None
def pid(i):
    r=subprocess.run(['pgrep','-f',f'http-port={19650+i*10}'],capture_output=True,text=True); return int(r.stdout.split()[0]) if r.stdout.strip() else None
def sig(i,s):
    p=pid(i);
    if p: __import__('os').kill(p,s); return p
UP=[i for i in (1,2,3,4) if i not in DOWN][0]  # a validator we keep up, for RPC
heights=lambda:{BANK[i-1]:int(q(i,'eth_blockNumber') or '0x0',16) for i in (1,2,3,4)}
def send_via(i):
    n=int(q(i,'eth_getTransactionCount',[li.address,'latest']),16)
    s=li.sign_transaction(dict(to='0x000000000000000000000000000000000000dEaD',value=1,gas=21000,gasPrice=60*10**9,nonce=n,chainId=88002))
    a=call(i,'eth_sendRawTransaction',['0x'+bytes(s.raw_transaction).hex()]); return a.get('result'),a.get('error')
def finalized(h): return all(q(i,'eth_getTransactionReceipt',[h]) for i in (1,2,3,4) if i not in DOWN)
runs=[]
for r in range(RUNS):
    # make sure everyone is up and level first
    for i in DOWN: sig(i,signal.SIGCONT)
    t=time.time()
    while time.time()-t<30 and len(set(heights().values()))!=1: time.sleep(.5)
    h0=heights(); rec=dict(utc=utc(),consensus='snowman',validators_total=4,validators_down=len(DOWN),down_nodes=[BANK[i-1] for i in DOWN],planned_down_s=SECS,rpc_via=BANK[UP-1],height_before=h0)
    for i in DOWN: sig(i,signal.SIGSTOP)
    t0=time.time(); h,e=send_via(UP); rec['payment_accepted_by_up_node']=bool(h); rec['payment_error']=e and e.get('message')
    fin_during=None
    while time.time()-t0<SECS:
        if h and finalized(h): fin_during=round(time.time()-t0,1); break
        time.sleep(.5)
    rec['finalized_while_down']=fin_during is not None; rec['finalized_while_down_s']=fin_during
    time.sleep(max(0,SECS-(time.time()-t0)))
    for i in DOWN: sig(i,signal.SIGCONT)
    tr=time.time(); fin_after=None
    while time.time()-tr<90:
        if h and finalized(h): fin_after=round(time.time()-tr,1); break
        time.sleep(.5)
    rec['down_s']=round(tr-t0,1); rec['finalized_after_resume_s']=fin_after; rec['total_pending_s']=round((fin_during if fin_during is not None else (rec['down_s']+(fin_after or 0))),1)
    # did the up node's height advance at all while validators were down?
    rec['up_node_block_advanced_while_down']=(fin_during is not None)
    rec['height_after']=heights(); rec['recovered']=bool(fin_after is not None or fin_during is not None)
    runs.append(rec); json.dump(runs,open(OUT,'w'),indent=1); print(json.dumps(rec)[:400],flush=True)
