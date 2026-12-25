"""Test 5: one compiled contract, two ledgers. usage: portability.py BESU_PORT RAYLS_PORT"""
import sys
from banktoken import *
def run(p):
    r=dict(client=rpc(p,'web3_clientVersion'),chain=rpc(p,'eth_chainId')); rc,e,_=send(p,a1,None,ART['bytecode'])
    if not rc: return dict(r,error=e)
    c=rc['contractAddress']; code=rpc(p,'eth_getCode',[c,'latest']); r.update(address=c,deploy_status=rc['status'],deploy_gas=int(rc['gasUsed'],16),code_keccak=keccak(hexstr=code).hex(),code_bytes=len(code)//2-1)
    calls=[('mint 1000',a1,enc('mint(address,uint256)',a1.address,1000)),('transfer 250',a1,enc('transfer(address,uint256)',a2.address,250)),('transfer more than the balance',a1,enc('transfer(address,uint256)',a2.address,9999)),('freeze account 2',a1,enc('setFrozen(address,bool)',a2.address,1)),('transfer from the frozen account',a2,enc('transfer(address,uint256)',a1.address,1))]
    r['calls']=[]
    for n,ac,d in calls:
        rc,e,_=send(p,ac,c,d,gas=200000); r['calls'].append(dict(call=n,status=rc and rc['status'],gas=rc and int(rc['gasUsed'],16),error=e,tx=rc and rc['transactionHash']))
    r['balance1']=int(ecall(p,c,enc('balanceOf(address)',a1.address))['result'],16); r['balance2']=int(ecall(p,c,enc('balanceOf(address)',a2.address))['result'],16)
    return r
o=dict(utc=utc(),bytecode_keccak=keccak(hexstr=ART['bytecode']).hex(),besu=run(int(sys.argv[1])),rayls=run(int(sys.argv[2])))
b,y=o['besu'],o['rayls']; o['same_code']=b.get('code_keccak')==y.get('code_keccak'); o['same_code_note']='issuer is an immutable, so it is part of the deployed code; both deploys use the same account'
o['same_results']=[c['status'] for c in b['calls']]==[c['status'] for c in y['calls']] and (b['balance1'],b['balance2'])==(y['balance1'],y['balance2'])
json.dump(o,open('../data/portability.json','w'),indent=1); print(o['same_code'],o['same_results']); [print(n,x['client'],x['deploy_gas'],x['balance1'],x['balance2'],[(c['call'],c['status'],c['gas'],c['error']) for c in x['calls']]) for n,x in (('besu',b),('rayls',y))]
