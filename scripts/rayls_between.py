"""Tests 9 and 10: Enygma payments between two banks on the local Rayls demo (rayls init --full).
usage: rayls_between.py pay|freeze|hubdown|bdown [runs]     env: TOKEN_A, RID (token address on A and its resource ID)"""
import sys,os
from banktoken import *
from eth_abi import encode,decode
A,B,HUB=8545,8546,3445; CID={A:12345,B:12346}; NM={A:'A',B:'B'}; X='full'
REG={HUB:'0x4A679253410272dd5232B3Ff7cF5dbB88f295319',A:'0x959922bE3CAee4b8Cd9a407cc3ac1C251C2007B1',B:'0x959922bE3CAee4b8Cd9a407cc3ac1C251C2007B1'}
RID=os.environ['RID']; ERR=json.load(open('../contracts/rayls-error-names.json')); OUT=f'../data/rayls-between-{sys.argv[1]}.json'; U=10**18; ME=a1.address
def cd(sel,types,vals): return sel+encode(types,vals).hex()
def view(p,to,data,types):
    r=ecall(p,to,data,ME); return decode(types,bytes.fromhex(r['result'][2:])) if 'result' in r else None
def contract(p,name): return view(p,REG[p],cd('0x35817773',['string'],[name]),['address'])[0]
TOK={A:os.environ['TOKEN_A']}; EP={p:contract(p,'Endpoint') for p in (A,B)}; REP={p:contract(p,'ParticipantStorage') for p in (A,B)}; PS=contract(HUB,'ParticipantStorage')
def token(p):
    if p not in TOK:
        t=view(p,EP[p],'0x11f50c85'+RID[2:],['address'])[0]
        if int(t,16): TOK[p]=t
    return TOK.get(p)
def bal(p): return view(p,token(p),enc('balanceOf(address)',ME),['uint256'])[0] if token(p) else 0
def internal(p,n=1):
    ok=0
    for _ in range(n): rc,e,_s=send(p,a1,token(p),enc('transfer(address,uint256)',a2.address,U)); ok+=bool(rc and rc['status']=='0x1')
    return ok
def name(e):
    d=e.get('data') if isinstance(e,dict) else None
    return ERR.get(d[:10],d[:10]) if isinstance(d,str) and len(d)>=10 else (e.get('message') if isinstance(e,dict) else e)
def cross(p,q,amt,wait=90):
    """pay amt tokens from chain p to chain q; time until the balance rises on q"""
    data='0x8be9e327'+encode(['address','uint256','uint256','(bytes32,address,bytes4,bytes)[]'],[ME,amt*U,CID[q],[]]).hex(); r=dict(utc=utc(),frm=NM[p],to=NM[q],amount=amt)
    dry=ecall(p,token(p),data,ME)
    if 'error' in dry: r.update(refused_on=NM[p]+"'s ledger",reason=name(dry['error']))
    b0,s0=bal(q),bal(p); rc,e,s=send(p,a1,token(p),data,gas=8_000_000); r.update(tx=rc and rc['transactionHash'],accepted_on_sender_ledger=bool(rc and rc['status']=='0x1'),sender_seconds=s)
    if not r['accepted_on_sender_ledger']: r['sender_balance_unchanged']=bal(p)==s0; return r
    return arrive(r,q,b0+amt*U,wait)
def arrive(r,q,target,wait):
    t=time.time()
    while time.time()-t<wait:
        try:
            if bal(q)>=target: r.update(arrived=True,arrival_seconds=round(time.time()-t+r.get('sender_seconds',0),1)); return r
        except Exception: pass
        time.sleep(.3)
    r.update(arrived=False,waited_s=wait); return r
def status(p,who):
    rows=view(p,REP[p],'0x195ec9ee',['(uint256,uint8,uint8,string,string,uint256,uint256,bool)[]'])[0]; return {x[0]:x[2] for x in rows}.get(who)
def setstatus(who,st):
    rc,e,_=send(HUB,a1,PS,cd('0x3a1b3d31',['uint256','uint8'],[who,st])); assert rc and rc['status']=='0x1',(e,rc); t=time.time()
    while time.time()-t<60 and not all(status(p,who)==st for p in (A,B)): time.sleep(.3)
    return dict(tx=rc['transactionHash'],seen_on_A=status(A,who)==st,seen_on_B=status(B,who)==st,seconds=round(time.time()-t,1))
out=dict(utc=utc(),token_A=TOK[A],resource_id=RID,steps=[])
def note(s,**k): out['steps'].append({'utc':utc(),'step':s,**k}); json.dump(out,open(OUT,'w'),indent=1); print(s,json.dumps(k)[:500],flush=True)
if __name__=='__main__':
    m=sys.argv[1]; n=int((sys.argv+[1])[2]) if len(sys.argv)>2 else 1
    if m=='pay':
        for i in range(n): note('A pays B',**cross(A,B,1001+i))
        note('B pays A',**cross(B,A,7))
    if m=='freeze':
        note('before: A pays B',**cross(A,B,11)); note('operator freezes B',**setstatus(12346,3))
        note('frozen: A pays B',**cross(A,B,12)); note('frozen: B pays A',**cross(B,A,13)); note('frozen: payments inside B',confirmed=internal(B,5),of=5); note('frozen: payments inside A',confirmed=internal(A,5),of=5)
        note('operator unfreezes B',**setstatus(12346,1)); note('after: A pays B',**cross(A,B,14)); note('after: B pays A',**cross(B,A,15))
    if m in ('hubdown','bdown'):
        C=f'{X}-private-network-hub-1' if m=='hubdown' else f'{X}-privacy-node-b-1'
        for i in range(n):
            b0=bal(B); docker('stop','-t','2',C); t0=time.time(); d='0x8be9e327'+encode(['address','uint256','uint256','(bytes32,address,bytes4,bytes)[]'],[ME,(21+i)*U,CID[B],[]]).hex()
            rc,e,s=send(A,a1,token(A),d,gas=8_000_000); r=dict(run=i+1,accepted_on_A=bool(rc and rc['status']=='0x1'),sender_seconds=s,payments_inside_A=internal(A,5)); time.sleep(max(0,30-(time.time()-t0)))
            docker('start',C); r['down_s']=round(time.time()-t0,1); arrive(r,B,b0+(21+i)*U,120); r['arrival_after_restart_s']=r.pop('arrival_seconds',None); note(f'{m}: A pays B while it is down',**r)
            note('after: a new payment A to B',**cross(A,B,2,60))
