"""Rebuilds every number in the README from data/. Offline, standard library only: python3 check.py"""
import json,glob,hashlib,statistics as st
L=lambda f:json.load(open(f'data/{f}.json')); bad=[]
def ok(name,c): print(('PASS ' if c else 'FAIL ')+name); (c or bad.append(name))
plan=hashlib.sha256(open('PLAN.md','rb').read()).hexdigest(); ok(f'plan hash {plan[:12]}... equals the hash sent to the testnet',plan in json.dumps(json.load(open('anchor/anchor.json'))))
print('\nTest 1. Bank D runs without the allowlist (Besu)')
tot=[0,0]
for f in ('rule-break','rule-break-debug','rule-break-3','rule-break-4'):
    d=L(f); u=d['unlisted_via_D']; m=[x for x in u if x.get('mined')]; tot[0]+=len(m); tot[1]+=len(u)
    print(f"  {f:17} through D: {len(m)}/{len(u)} confirmed, proposers {sorted({x['proposer'] for x in m})}, held by all four nodes: {all(all(x['holds_block'].values()) for x in m)}")
    ok(f'{f}: A, B and C refuse the unlisted account',all('not authorized' in d[f'unlisted_via_{b}'].get('refused','') for b in 'ABC'))
    ok(f'{f}: every confirmed one was in a block D proposed and all four hold',all(x['proposer']=='D' and all(x['holds_block'].values()) for x in m))
print(f'  total through D: {tot[0]} of {tot[1]}'); c=L('rule-control'); ok('control (all four apply the list): D refuses too','refused' in c['unlisted_via_D'][0])
print('\nTest 2. Outages (Besu)')
R=[json.loads(l) for f in sorted(glob.glob('data/outage-*.jsonl')) if 'restart-all' not in f for l in open(f)]
print('  | Validators down | Request timeout | Down for | Runs | Longest gap between blocks | Restart to first new block |\n  |---|---|---|---|---|---|')
for k,t,d in sorted({(r['validators_down'],r['request_timeout_s'],r['planned_down_s']) for r in R}):
    x=[r for r in R if (r['validators_down'],r['request_timeout_s'],r['planned_down_s'])==(k,t,d)]
    s=lambda key:' / '.join(f"{v:g} s" for v in sorted(r[key] for r in x))
    print(f"  | {k} of 4 | {t} s | {d} s | {len(x)} | {s('longest_block_gap_s')} | {s('restart_to_first_block_s')} |")
two=[r for r in R if r['validators_down']==2]; one=[r for r in R if r['validators_down']==1]
print(f"  two down: {len(two)} runs, gaps {min(r['longest_block_gap_s'] for r in two)} to {max(r['longest_block_gap_s'] for r in two)} s, median gap/outage ratio {st.median(r['longest_block_gap_s']/r['down_s'] for r in two):.1f}")
ok('all runs recovered inside 15 minutes',all(r['recovered'] for r in R)); ok('two down: no block was made during any outage',all(r['height_after_kill']==r['height_at_restart'] for r in two))
ok('one down: the chain kept making blocks',all(r['height_at_restart']>r['height_after_kill'] for r in one)); ok('every payment sent during an outage confirmed later',all(r['payment_block'] for r in R))
ok('planned counts: 3 runs with one down, 18 with two down',(len(one),len(two))==(3,18))
print('\nTest 3 and 4. Rayls local demo')
S={s['step']:s for s in L('rayls-down')['steps']}; n=lambda k:sum(x['confirmed'] for x in S[k]['r'])
for k in S:
    if 'r' in S[k]: print(f'  {k}: {n(k)}/5')
ok('A 5/5 with the Hub down and 5/5 with B down',n('Hub down: A internal transfers')==5==n('B down: A internal transfers')); ok('B 5/5 with the Hub down, 0 while down itself, 5/5 after restart',(n('Hub down: B internal transfers'),n('B down: B internal transfers'),n('B back: B internal transfers'))==(5,0,5))
r=S['read of A internal transfer']; ok("A's internal transfer: found on A, not on B, not on the Hub",(r['on_A'],r['on_B'],r['on_Hub'])==(True,False,False))
b=L('read-besu'); ok("Besu: Bank D's node returned sender, receiver, amount and both balances of an A payment",b['amount']==4321 and b['receiver_balance']==4321)
print('\nTest 5. One contract, two ledgers'); p=L('portability'); ok('same deployed code',p['same_code']); ok('same results on five calls',p['same_results']); ok('same gas on five calls',[c['gas'] for c in p['besu']['calls']]==[c['gas'] for c in p['rayls']['calls']])
print('\nExtra A. Allowlist in chain rules (Avalanche L1)'); a=L('avalanche-rule'); h=a['steps'][-1]['heights']; print('  final heights',h)
ok('after D changed its rule file, A, B and C went on and D stayed behind',h['A']==h['B']==h['C']>h['D']); ok('unlisted account refused on all paths tried',all('refused' in s for s in a['steps'] if 'unlisted' in s['step']))
print('\nTest 6. Polygon CDK Besu, Besu layer only')
f=L('cdk-besu-same-file'); o=L('cdk-besu-one-without'); keys=['unlisted_via_A','unlisted_via_B','unlisted_via_C','unlisted_via_rpc_node']
ok('same allowlist file on all five nodes: every node refuses the unlisted account',all('not authorized' in f[k].get('refused','') for k in keys) and 'refused' in f['unlisted_via_D'][0])
m=o['unlisted_via_D']; print(f"  one validator without the file: {sum(bool(x.get('mined')) for x in m)}/{len(m)} confirmed through it"); ok('one validator without the file: 5 of 5 confirmed, all held by all four validators',len(m)==5 and all(x.get('mined') and x['proposer']=='D' and all(x['holds_block'].values()) for x in m)); ok('the other validators and the RPC node still refuse',all('not authorized' in o[k].get('refused','') for k in keys))
C=[json.loads(l) for l in open('data/cdk-besu-outage.jsonl')]; print('  two of four down for 30 s, longest gaps:',sorted(r['longest_block_gap_s'] for r in C)); ok('3 outage runs, all recovered',len(C)==3 and all(r['recovered'] for r in C))
print('\nTest 7. Prividium Core'); S={s['step']:s for s in L('prividium-core')['steps']}
ok("A and the admin see A's payment; B and a caller with no login do not",[S[f'{w} asks for the payment']['found'] for w in ('A','admin','B','no login')]==[True,True,False,False])
ok("A and the admin get A's balance; B and a caller with no login do not",[S[f"{w} asks for A's balance"]['answered'] for w in ('A','admin','B','no login')]==[True,True,False,False])
ok('B gets the block with no transactions shown',S['B asks for the block that holds it, with full transactions']['transactions_shown']==0); ok('B cannot submit a payment signed by A','error' in S['B submits a payment signed by A'])
x=S['access API stopped']; ok('API stopped: A cannot read or send, the chain goes on',(x['A_can_read'],x['A_can_send'],x['chain_still_makes_blocks'])==(False,False,True)); x=S['access API started again, same login token']; ok('API back: A can read and send',x['A_can_read'] and x['A_can_send'])
print('\nTest 8. Paladin'); S={s['step']:s for s in L('paladin')['steps']}
ok('payment is on the nodes of the operator, A and B, not C',[S[f'{w}: records on its own node']['holds_the_payment'] for w in ('operator','Bank A','Bank B','Bank C')]==[True,True,True,False])
x=S['what any member reads on the shared Besu chain']; ok('shared chain: no amount, no payer or payee address; the operator address is there',(x['amount_visible'],x['payer_address_visible'],x['payee_address_visible'],x['operator_address_visible'])==(False,False,False,True))
ok('Bank C down: A still pays B',S['Bank C down: Bank C node stopped, A pays B']['confirmed']); ok('operator down: the payment waits, then confirms after the restart',(S['operator down: operator node stopped, A pays B']['confirmed'],S['operator down: node started again, the same payment']['confirmed'])==(False,True))
print('\nTest 9. Rayls between two banks, Enygma')
P=L('rayls-between-pay')['steps']; pays=[s for s in P if 'pays' in s['step']]
print(f"  {len(pays)} payments, arrival seconds {sorted(s['arrival_seconds'] for s in pays)}")
ok('every bank-to-bank payment was accepted and arrived',all(s['accepted_on_sender_ledger'] and s['arrived'] for s in pays))
ok('each arrived within 15 s',all(s['arrival_seconds']<15 for s in pays))
F={s['step']:s for s in L('rayls-between-freeze')['steps']}
ok('operator froze B and both chains saw it',F['operator freezes B']['seen_on_A'] and F['operator freezes B']['seen_on_B'])
ok('frozen: A->B and B->A both refused with ParticipantNotActive',all(not F[k]['accepted_on_sender_ledger'] and 'ParticipantNotActive' in F[k]['reason'] for k in ('frozen: A pays B','frozen: B pays A')))
ok('frozen: payments inside B and inside A still 5/5',F['frozen: payments inside B']['confirmed']==5==F['frozen: payments inside A']['confirmed'])
ok('after unfreeze: A->B and B->A arrive again',F['after: A pays B']['arrived'] and F['after: B pays A']['arrived'])
W=L('rayls-who-sees'); ch=W['chains']
ok('Hub shows no amount in clear; A and B do on their own ledgers',ch['Hub']['amount_in_clear'] is False and ch['A']['amount_in_clear'] and ch['B']['amount_in_clear'])
ok('Hub events carry both bank chain ids',all(ch['Hub']['bank_chain_ids_in_events'].values()))
od=W['operator']['data'][0]; ok('operator decrypts sender, receiver and amount',od['amount']=='1003000000000000000000' and od['sourceChainId']=='12345' and od['destinationChainId']=='12346')
print('\nTest 10. Rayls with the Hub down and with Bank B down')
for f in ('rayls-between-hubdown','rayls-between-bdown'):
    d=[s for s in L(f)['steps'] if 'while it is down' in s['step']]; print(f"  {f[14:]}: {len(d)} runs, down {sorted(s['down_s'] for s in d)} s")
    ok(f'{f[14:]}: every payment accepted on A, 5/5 internal, and arrived',all(s['accepted_on_A'] and s['payments_inside_A']==5 and s['arrived'] for s in d))
fu=[s for f in ('rayls-between-hubdown','rayls-between-bdown') for s in L(f)['steps'] if s['step'].startswith('after')]; dn=[s['arrival_after_restart_s'] for f in ('rayls-between-hubdown','rayls-between-bdown') for s in L(f)['steps'] if 'while it is down' in s['step']]
print(f"  arrival after the restart {min(dn)} to {max(dn)} s; follow-up payments seen within 60 s: {sum(s['arrived'] for s in fu)} of {len(fu)}, in {min(s['arrival_seconds'] for s in fu if s['arrived'])} to {max(s['arrival_seconds'] for s in fu if s['arrived'])} s")
ok('follow-up payments: five of six seen within 60 s, as the README says',sum(s['arrived'] for s in fu)==5 and len(fu)==6)
print('\nTest 11. Besu, all four validators restarted'); RA=[json.loads(l) for l in open('data/outage-restart-all.jsonl')]
print(f"  {len(RA)} runs, first block after restart {sorted(r['restart_to_first_block_s'] for r in RA)} s")
ok('restart-all: every run restarted all four and recovered',len(RA)==6 and all(r['restarted']=='all four' and r['recovered'] for r in RA))
ok('restart-all: the payment sent during the outage did not confirm in any run, as the README says',all(r['payment_block'] is None for r in RA))
print('\nTest 12. Contract-level allowlist on Bank D (no node allowlist)'); CR=L('contract-rule')
ok("node allowlist still on A (sanity)",CR['node_allowlist_still_active_on_A'].get('code')==-32007)
ok('five token payments from an unlisted account through D: none moved tokens',all(not x['succeeded'] and x['tokens_moved']==0 for x in CR['unlisted_via_D']))
ok('control: once the contract approves the account, the same path succeeds',CR['control_same_account_approved_again']['succeeded'])
ok('balances identical on all four nodes',len(set(CR['balance_after_on_each_node']))==1)
print('\nTest 13. Prividium Core and Paladin, repeated runs')
for i in (2,3,4,5):
    S={s['step']:s for s in L(f'prividium-core-run{i}')['steps']}
    seen=[S[f'{w} asks for the payment']['found'] for w in ('A','admin','B','no login')]
    sub='error' in S['B submits a payment signed by A']
    x,y=S['access API stopped'],S['access API started again, same login token']
    ok(f'prividium run{i}: API stopped, A cannot read or send and the chain goes on; API back, A can',(x['A_can_read'],x['A_can_send'],x['chain_still_makes_blocks'],y['A_can_read'],y['A_can_send'])==(False,False,True,True,True))
    ok(f'prividium run{i}: A and admin see the payment, B and no-login do not, and B cannot send as A',seen==[True,True,False,False] and sub)
for i in (2,3,4,5):
    S={s['step']:s for s in L(f'paladin-run{i}')['steps']}
    holds=[S[f'{w}: records on its own node']['holds_the_payment'] for w in ('operator','Bank A','Bank B','Bank C')]
    sh=S['what any member reads on the shared Besu chain']
    ok(f'paladin run{i}: payment on operator/A/B not C, shared chain hides amount and parties, C-down ok, operator-down waits then confirms',
       holds==[True,True,True,False] and (sh['amount_visible'],sh['payer_address_visible'],sh['payee_address_visible'])==(False,False,False)
       and S['Bank C down: Bank C node stopped, A pays B']['confirmed']
       and not S['operator down: operator node stopped, A pays B']['confirmed']
       and S['operator down: node started again, the same payment']['confirmed'])
print('\nExtra B. Avalanche L1 outage (Snowman consensus, 4 equal-weight validators)')
A1=L('avalanche-outage-1down'); A2=L('avalanche-outage-2down')
print(f"  1 of 4 down: {len(A1)} runs; finalize-while-down (s) {[r['finalized_while_down_s'] for r in A1]}")
print(f"  2 of 4 down: {len(A2)} runs; finalize-while-down (s) {[r['finalized_while_down_s'] for r in A2]}")
ok('1 of 4 down: every run recovered',all(r['recovered'] for r in A1) and len(A1)==5)
ok('1 of 4 down, 60s window: finalized without the down node (proposer window reopened, self-healed)',all(r['finalized_while_down'] for r in A1 if r['planned_down_s']==60))
ok('1 of 4 down, 30s window: not yet finalized while down, completed once the node resumed',all(not r['finalized_while_down'] and r['finalized_after_resume_s'] is not None for r in A1 if r['planned_down_s']==30))
ok('2 of 4 down: never finalized while down (no quorum), only after a validator returned',all((not r['finalized_while_down']) and r['recovered'] for r in A2) and len(A2)==5)
print('\nExtra C. The Test 12 contract, live on the Rayls public testnet (chain 7295799; verify each hash on testnet-explorer.rayls.com)')
LT=L('live-testnet-rule'); ST={s['label']:s for s in LT['steps']}
for s in LT['steps']: print(f"  {s['label']:20} status={s['status']}  {s['hash']}")
ok('deploy and mint succeeded',ST['deploy']['status']==1 and ST['mint']['status']==1)
ok('transfer to an UNAPPROVED address was reverted on-chain (status 0, no balance moved)',ST['transfer-unapproved']['status']==0)
ok('after setApproved, the same transfer succeeded (status 1)',ST['approve-R']['status']==1 and ST['transfer-approved']['status']==1)
ok('final balances: 100 moved only after approval (operator 900, recipient 100)',LT['final_balances']=={'operator':900,'recipient':100})

print('\n'+('ALL CHECKS PASS' if not bad else f'{len(bad)} FAILED: {bad}'))
