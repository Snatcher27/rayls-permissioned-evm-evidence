"""Test 8. Noto private token on four Paladin nodes: 1 operator (issuer and notary), 2 Bank A, 3 Bank B, 4 Bank C."""
import json,time,subprocess,os
from pal import p
from lib import utc,rpc
DATA=os.environ.get('DATA','../data/paladin.json')
B=9211; S='string'; U='uint256'
i=lambda n,t:dict(name=n,type=t)
F=lambda n,ins,outs=[]:dict(type='function',name=n,inputs=ins,outputs=outs,stateMutability='nonpayable')
ABI=[F('mint',[i('to',S),i('amount',U),i('data','bytes')]),F('transfer',[i('to',S),i('amount',U),i('data','bytes')]),dict(F('balanceOf',[i('account',S)],[i('totalStates',U),i('totalBalance',U),i('overflow','bool')]),stateMutability='view')]
CON=dict(type='constructor',inputs=[i('name',S),i('symbol',S),i('notary',S),i('notaryMode',S),dict(name='options',type='tuple',components=[dict(name='basic',type='tuple',components=[i('restrictMint','bool'),i('allowBurn','bool'),i('allowLock','bool')])])])
out=dict(utc=utc(),image='lfdecentralizedtrust/paladin@sha256:2ed4b235b5613cc873ee2d9a64152caafed38280a10e15d3bd0b241b9f3f82f9',steps=[])
def step(n,**k): out['steps'].append(dict(utc=utc(),step=n,**k)); json.dump(out,open(DATA,'w'),indent=1); print(n,json.dumps(k)[:420],flush=True)
def wait(n,tx,s=30):
    t=time.time()
    while time.time()-t<s:
        r=p(n,'ptx_getTransactionReceipt',tx)
        if r: return r,round(time.time()-t,1)
        time.sleep(.3)
    return None,s
def send(n,fn,frm,tok,**d): return p(n,'ptx_sendTransaction',dict(type='private',abi=ABI,function=fn,to=tok,**{'from':frm},data=dict(data='0x',**d)))
def bal(n,who,frm): 
    try: return p(n,'ptx_call',dict(type='private',domain='noto',abi=ABI,function='balanceOf',to=T,data=dict(account=who),**{'from':frm}))
    except Exception as e: return dict(error=str(e)[:200])
NODES=((1,'operator@node1'),(2,'bankA@node2'),(3,'bankB@node3'),(4,'bankC@node4')); NM={1:'operator',2:'Bank A',3:'Bank B',4:'Bank C'}
import sys
def dk(*a): subprocess.run(['docker',*a],check=True,capture_output=True)
def up(n):
    t=time.time()
    while time.time()-t<60:
        try: p(n,'transport_nodeName',t=2); return round(time.time()-t,1)
        except Exception: time.sleep(.5)
def pay(n,label,s=30,amount=100):
    t=send(2,'transfer','bankA@node2',T,to='bankB@node3',amount=amount); r,w=wait(2,t,s); step(label,confirmed=bool(r and r['success']),seconds=w,error=r and r.get('failureMessage')); return t
if sys.argv[1]=='read':
    tx=p(1,'ptx_sendTransaction',dict(type='private',domain='noto',abi=[CON],function='',**{'from':'operator@node1'},data=dict(name='Deposit',symbol='DEP',notary='operator@node1',notaryMode='basic',options=dict(basic=dict(restrictMint=True,allowBurn=True,allowLock=True)))))
    r,s=wait(1,tx); T=r['contractAddress']; step('deploy token, notary on node 1',seconds=s,token=T); time.sleep(3)
    r,s=wait(1,send(1,'mint','operator@node1',T,to='bankA@node2',amount=1000000)); step('mint 1000000 to Bank A',ok=bool(r and r['success']),seconds=s,error=r and r.get('failureMessage')); time.sleep(3)
    t=send(2,'transfer','bankA@node2',T,to='bankB@node3',amount=432123); r,s=wait(2,t); step('Bank A pays Bank B 432123',confirmed=bool(r and r['success']),seconds=s,chain_tx=r and r.get('transactionHash'),error=r and r.get('failureMessage')); time.sleep(4); H=r['transactionHash']
    ids={n:p(n,'ptx_resolveVerifier',w,'ecdsa:secp256k1','eth_address') for n,w in NODES}
    schema=[x for x in p(1,'pstate_listSchemas','noto') if 'NotoCoin' in x['signature']][0]
    for n,w in NODES:
        st=p(n,'pstate_queryContractStates','noto',T,schema['id'],dict(limit=50),'all'); step(f'{NM[n]}: records on its own node',coins=[x['data'].get('amount') for x in st],holds_the_payment='432123' in [x['data'].get('amount') for x in st]); step(f"{NM[n]} asks its own node for Bank B's balance",answer=bal(n,'bankB@node3',w))
    c=rpc(B,'eth_getTransactionByHash',[H]); rc=rpc(B,'eth_getTransactionReceipt',[H]); blob=(c['input']+json.dumps(rc['logs'])+c['from']).lower()
    step('what any member reads on the shared Besu chain',tx=H,token_contract=T,submitted_by=c['from'],amount_visible=hex(432123)[2:].rjust(64,'0') in blob,payer_address_visible=ids[2][2:].lower() in blob,payee_address_visible=ids[3][2:].lower() in blob,operator_address_visible=ids[1][2:].lower() in blob)
else:
    out=json.load(open(DATA)); T=[s for s in out['steps'] if s['step'].startswith('deploy')][-1]['token']
    who,key=int(sys.argv[1]),sys.argv[2]
    pay(0,f'{key}: before, all up',30); dk('stop','-t','3',f'paladin-{who}'); t=pay(0,f'{key}: {NM[who]} node stopped, A pays B',30); dk('start',f'paladin-{who}'); u=up(who)
    if not out['steps'][-1]['confirmed']:
        r,s=wait(2,t,55); step(f'{key}: node started again, the same payment',confirmed=bool(r and r['success']),waited_s=s)
    pay(0,f'{key}: after, all up, a new payment',30)
