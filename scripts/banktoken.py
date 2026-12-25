import json
from lib import *
from eth_account import Account
from eth_utils import keccak,to_checksum_address
ART=json.load(open('../contracts/BankToken.json'))
K1='0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80'; K2='0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d'  # public Hardhat test keys
a1,a2=Account.from_key(K1),Account.from_key(K2)
def enc(sig,*args): return '0x'+keccak(text=sig)[:4].hex()+''.join((x[2:] if isinstance(x,str) else hex(int(x))[2:]).rjust(64,'0').lower() for x in args)
def send(port,ac,to,data,gas=2_000_000,wait=20):
    """returns (receipt or None, error, seconds)"""
    t=time.time()
    try:
        n=int(call(port,'eth_getTransactionCount',[ac.address,'latest'])['result'],16); cid=int(call(port,'eth_chainId')['result'],16)
        tx=dict(value=0,gas=gas,gasPrice=0,nonce=n,chainId=cid,data=data)
        if to: tx['to']=to_checksum_address(to)
        r=call(port,'eth_sendRawTransaction',['0x'+bytes(ac.sign_transaction(tx).raw_transaction).hex()])
    except Exception as e: return None,type(e).__name__,round(time.time()-t,2)
    if 'error' in r: return None,r['error'],round(time.time()-t,2)
    while time.time()-t<wait:
        rc=rpc(port,'eth_getTransactionReceipt',[r['result']])
        if rc: return rc,None,round(time.time()-t,2)
        time.sleep(.1)
    return None,'not mined in %ss: %s'%(wait,r['result']),round(time.time()-t,2)
def ecall(port,to,data,frm=None): 
    q=dict(to=to,data=data); 
    if frm: q['from']=frm
    return call(port,'eth_call',[q,'latest'])
