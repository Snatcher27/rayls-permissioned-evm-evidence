"""Tests 3 and 4 on the local Rayls demo stack. usage: rayls_down.py CONTAINER_PREFIX"""
import sys
from banktoken import *
X=sys.argv[1]; A,B,HUB=8545,8546,3445; HC,BC=f'{X}-private-network-hub-1',f'{X}-privacy-node-b-1'
out=dict(utc=utc(),clients={n:dict(client=rpc(p,'web3_clientVersion'),chain=rpc(p,'eth_chainId')) for n,p in (('A',A),('B',B),('Hub',HUB))},steps=[])
def save(): json.dump(out,open('../data/rayls-down.json','w'),indent=1)
def note(s,**k): r=dict(utc=utc(),step=s,**k); out['steps'].append(r); save(); print(r,flush=True)
tok={}
for n,p in (('A',A),('B',B)):
    rc,e,s=send(p,a1,None,ART['bytecode']); tok[n]=rc and rc['contractAddress']; note(f'deploy on {n}',address=tok[n],error=e,status=rc and rc['status'])
    rc,e,s=send(p,a1,tok[n],enc('mint(address,uint256)',a1.address,1000000)); note(f'mint on {n}',error=e,status=rc and rc['status'])
def five(n,p):
    r=[]
    for i in range(5):
        rc,e,s=send(p,a1,tok[n],enc('transfer(address,uint256)',a2.address,100+i)); r.append(dict(confirmed=bool(rc and rc['status']=='0x1'),seconds=s,error=e,tx=rc and rc['transactionHash']))
        if e: break
    return r
note('all up: A internal transfers',r=five('A',A)); note('all up: B internal transfers',r=five('B',B))
# who can read A's internal transfer
tx=out['steps'][-2]['r'][0]['tx']; bal=enc('balanceOf(address)',a1.address)
note('read of A internal transfer',tx=tx,on_A=bool(rpc(A,'eth_getTransactionByHash',[tx])),on_B=bool(rpc(B,'eth_getTransactionByHash',[tx])),on_Hub=bool(rpc(HUB,'eth_getTransactionByHash',[tx])),
     balance_on_A=int(ecall(A,tok["A"],bal)['result'],16),code_on_Hub=rpc(HUB,'eth_getCode',[tok['A'],'latest']))
docker('stop','-t','2',HC); time.sleep(1); note('Hub stopped',hub_answers=height(HUB) is not None)
note('Hub down: A internal transfers',r=five('A',A)); note('Hub down: B internal transfers',r=five('B',B))
docker('start',HC); t=time.time()
while height(HUB) is None and time.time()-t<60: time.sleep(.5)
note('Hub started again',seconds=round(time.time()-t,1),height=height(HUB))
docker('stop','-t','2',BC); time.sleep(1); note('B stopped',b_answers=height(B) is not None)
note('B down: A internal transfers',r=five('A',A)); note('B down: B internal transfers',r=five('B',B))
docker('start',BC); t=time.time()
while height(B) is None and time.time()-t<60: time.sleep(.5)
note('B started again',seconds=round(time.time()-t,1)); note('B back: B internal transfers',r=five('B',B)); 
