"""Test 9c: what A, B, the Hub and the operator's governance service show of one payment."""
import sys,urllib.request; sys.argv=['x','pay']
from rayls_between import *
AMT=1003; pay=[s for s in json.load(open('../data/rayls-between-pay.json'))['steps'] if s['amount']==AMT][0]
api=lambda p:json.load(urllib.request.urlopen('http://127.0.0.1:9100'+p))
def scan(p,lo,hi):
    """every transaction input and log of the chain in the block range, as one hex text"""
    t='';n=0
    for b in range(lo,hi+1):
        k=rpc(p,'eth_getBlockByNumber',[hex(b),True])
        for x in k['transactions']: t+=(x['from']+x['input']+(x['to'] or '')).lower(); n+=1
    for l in rpc(p,'eth_getLogs',[dict(fromBlock=hex(lo),toBlock=hex(hi))]): t+=l['data'].lower()+''.join(l['topics'])
    return t,n
def blk(p,ts):
    lo,hi=0,height(p)
    while lo<hi:
        m=(lo+hi)//2
        if int(rpc(p,'eth_getBlockByNumber',[hex(m),False])['timestamp'],16)<ts: lo=m+1
        else: hi=m
    return lo
import calendar; t0=calendar.timegm(time.strptime(pay['utc'],'%Y-%m-%dT%H:%M:%SZ')); amt=format(AMT*U,'064x'); w=ME[2:].lower(); r=dict(payment=pay,search_window_s=[-1,12],chains={})
for n,p in (('A',A),('B',B),('Hub',HUB)):
    lo,hi=blk(p,t0-1),blk(p,t0+12); t,c=scan(p,lo,hi); r['chains'][n]=dict(blocks=[lo,hi],transactions=c,amount_in_clear=amt in t,payer_and_payee_wallet_found=w in t)
    if n=='Hub':
        logs=''.join(x['data']+''.join(x['topics']) for x in rpc(p,'eth_getLogs',[dict(fromBlock=hex(lo),toBlock=hex(hi))])).lower()
        r['chains'][n]['bank_chain_ids_in_events']={str(i):format(i,'064x') in logs for i in (12345,12346)}
rows=api('/audit/transactions?limit=50')['data']; r['operator']=None
for x in rows:
    d=api('/audit/transactions/enygma/batch/'+x['id'])
    if str(AMT*U) in json.dumps(d): r['operator']=d; break
json.dump(r,open('../data/rayls-who-sees.json','w'),indent=1); print(json.dumps(r,indent=1)[:4200])
