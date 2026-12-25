"""One bank's node does not apply the allowlist. rule_break.py NAME BASEPORT OUT.json WORKDIR [rpc]  (rpc: also try node 5, a non-validating RPC node)"""
import sys,json,os
from lib import *
from eth_account import Account
name,P,out,W=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4]
BANK='ABCD'
vals={'0x'+l.split()[1][2:].lower():BANK[int(l.split()[0])-1] for l in open(f'{W}/{name}/validators.txt')}
un=Account.from_key('0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d')  # public Hardhat test key 2, funded, NOT on the list
li=Account.from_key('0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80')  # listed
end=time.time()+40
while time.time()<end and not all((height(P+i) or 0)>=4 for i in (1,2,3,4)): time.sleep(.5)
def send(ac,port,nonce):
    s=ac.sign_transaction(dict(to='0x000000000000000000000000000000000000dEaD',value=1,gas=21000,gasPrice=0,nonce=nonce,chainId=1337))
    return call(port,'eth_sendRawTransaction',['0x'+bytes(s.raw_transaction).hex()])
def nonce(ac,port):
    for _ in range(20):
        x=rpc(port,'eth_getTransactionCount',[ac.address,'latest'])
        if x: return int(x,16)
        time.sleep(.5)
    raise SystemExit('no answer')
def show(ans,wait=20):
    if 'error' in ans: return dict(refused=ans['error']['message'],code=ans['error']['code'])
    h=ans['result']; e=time.time()+wait; rc=None
    while time.time()<e and not rc: rc=rpc(P+1,'eth_getTransactionReceipt',[h]); time.sleep(.2)
    if not rc: return dict(tx=h,mined=False,waited_s=wait)
    b=rc['blockNumber']; blk=rpc(P+1,'eth_getBlockByNumber',[b,False]); time.sleep(1)
    same={BANK[i-1]:(rpc(P+i,'eth_getBlockByNumber',[b,False]) or {}).get('hash')==blk['hash'] for i in (1,2,3,4)}
    return dict(tx=h,mined=True,status=rc['status'],block=int(b,16),proposer=vals.get(blk['miner'].lower(),blk['miner']),holds_block=same)
r=dict(net=name,utc=utc(),client=rpc(P+1,'web3_clientVersion'),listed=li.address,unlisted=un.address)
r['listed_via_A']=show(send(li,P+1,nonce(li,P+1)))
for i,b in zip((1,2,3),'ABC'): r[f'unlisted_via_{b}']=show(send(un,P+i,nonce(un,P+i)))
r['unlisted_via_D']=[]
for k in range(5):
    x=show(send(un,P+4,nonce(un,P+4))); r['unlisted_via_D'].append(x)
    if 'refused' in x or not x.get('mined'): break
if len(sys.argv)>5: r['unlisted_via_rpc_node']=show(send(un,P+5,nonce(un,P+5)))
json.dump(r,open(out,'w'),indent=1); print(json.dumps(r,indent=1))
