"""Test 12. Bank D has no node allowlist, but the token contract checks its own list. contract_rule.py NAME BASEPORT OUT.json"""
import sys
from banktoken import *
N,P,O=sys.argv[1],int(sys.argv[2]),sys.argv[3]; L=json.load(open('../contracts/ListedToken.json')); D=P+4
a=lambda x:x.address
end=time.time()+40
while time.time()<end and not all((height(P+i) or 0)>=4 for i in (1,2,3,4)): time.sleep(.5)
rc,e,_=send(P+1,a1,None,L['bytecode']); T=rc['contractAddress']
for d in (enc('mint(address,uint256)',a(a1),1000),enc('setApproved(address,uint256)' if 0 else 'setApproved(address,bool)',a(a2),1),enc('mint(address,uint256)',a(a2),1000),enc('setApproved(address,bool)',a(a2),0)):
    rc,e,_=send(P+1,a1,T,d); assert rc and rc['status']=='0x1',(e,rc)
bal=lambda p,x:int(ecall(p,T,enc('balanceOf(address)',x))['result'],16)
r=dict(net=N,utc=utc(),client=rpc(P+1,'web3_clientVersion'),token=T,balance_before=bal(P+1,a(a2)))
r['node_allowlist_still_active_on_A']=send(P+1,a2,T,enc('transfer(address,uint256)',a(a1),1),gas=200000)[1]
r['unlisted_via_D']=[]
for k in range(5):
    rc,e,_=send(D,a2,T,enc('transfer(address,uint256)',a(a1),10),gas=200000); r['unlisted_via_D'].append(dict(error=e,in_block=bool(rc),tx=rc and rc['transactionHash'],succeeded=bool(rc and rc['status']=='0x1'),tokens_moved=len(rc['logs']) if rc else 0))
rc,e,_=send(P+1,a1,T,enc('setApproved(address,bool)',a(a2),1)); rc,e,_=send(D,a2,T,enc('transfer(address,uint256)',a(a1),10),gas=200000); r['control_same_account_approved_again']=dict(succeeded=bool(rc and rc['status']=='0x1'))
time.sleep(3); r['balance_after_on_each_node']=[bal(P+i,a(a2)) for i in (1,2,3,4)]
json.dump(r,open(O,'w'),indent=1); print(json.dumps(r,indent=1))
