"""Five local AvalancheGo nodes. Nodes 1-4 (Banks A-D) validate a permissioned EVM chain whose genesis holds the
transaction allowlist. usage: avax_net.py start1 | start2 SUBNET CHAIN [LOOSEN_AT_UNIX]"""
import sys,os,json,subprocess,time,shutil
H=os.environ['AVA_HOME']; ST=f'{H}/ago/staking/local'; BIN=f'{H}/avalanchego-patched'; R=f'{H}/run'
VM='srEXiWaHuhNyGwPUi444Tu47ZEDwxTWrbQiuD7FmgSAQ6X7Dy'
IDS=['NodeID-7Xhw2mDxuDS44j42TCB6U5579esbSt3Lg','NodeID-MFrZFVCXPv5iCn6M9K6XduxGTYp891xXZ','NodeID-NFBbbJ4qCmNaCzeW7sxErhvWqvEQMnYcN','NodeID-GWPcbFJZFfZreETSoWjPimr846mXEKCtu','NodeID-P7oB2McjBGgW2NXXWVYjV8JEDFoW9xDE5']
mode=sys.argv[1]
if mode=='start1':
    shutil.rmtree(R,ignore_errors=True); os.makedirs(f'{R}/plugins'); shutil.copy(f'{H}/subnet-evm-patched',f'{R}/plugins/{VM}')
    g=json.load(open(f'{H}/ago/genesis/genesis_local.json')); g['networkID']=88001; g['startTime']=int(time.time())-60
    json.dump(g,open(f'{R}/genesis.json','w'))
    ls,un='0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266','0x70997970C51812dc3A010C7d01b50e0d17dc79C8'
    json.dump({"config":{"chainId":88002,"feeConfig":{"gasLimit":8000000,"targetBlockRate":2,"minBaseFee":25000000000,"targetGas":15000000,"baseFeeChangeDenominator":36,"minBlockGasCost":0,"maxBlockGasCost":1000000,"blockGasCostStep":200000},
     "txAllowListConfig":{"blockTimestamp":0,"adminAddresses":[ls]}},"nonce":"0x0","timestamp":hex(int(time.time())-30),"gasLimit":"0x7a1200","difficulty":"0x0","mixHash":"0x"+"0"*64,"coinbase":"0x"+"0"*40,"extraData":"0x","number":"0x0","gasUsed":"0x0","parentHash":"0x"+"0"*64,
     "alloc":{a[2:]:{"balance":"0xd3c21bcecceda1000000"} for a in (ls,un)}},open(f'{R}/l1genesis.json','w'))
for i in range(1,6):
    d=f'{R}/n{i}'; os.makedirs(f'{d}/chains',exist_ok=True)
    a=[BIN,'--network-id=88001',f'--genesis-file={R}/genesis.json',f'--data-dir={d}',f'--plugin-dir={R}/plugins',f'--http-port={19650+i*10}',f'--staking-port={19651+i*10}',f'--staking-tls-cert-file={ST}/staker{i}.crt',f'--staking-tls-key-file={ST}/staker{i}.key',f'--staking-signer-key-file={ST}/signer{i}.key','--public-ip=127.0.0.1','--network-allow-private-ips=true','--sybil-protection-enabled=true','--log-level=info','--fd-limit=20000','--proposervm-use-current-height=true',f'--chain-config-dir={d}/chains']
    if i>1: a+=['--bootstrap-ips=127.0.0.1:19661',f'--bootstrap-ids={IDS[0]}']
    else: a+=['--bootstrap-ips=','--bootstrap-ids=']
    if mode=='start2':
        a.append(f'--track-subnets={sys.argv[2]}')
        c=f'{d}/chains/{sys.argv[3]}'; os.makedirs(c,exist_ok=True)
        json.dump({"local-txs-enabled":True,"log-level":"debug"},open(f'{c}/config.json','w'))
        if i==4 and len(sys.argv)>4: json.dump({"precompileUpgrades":[{"txAllowListConfig":{"blockTimestamp":int(sys.argv[4]),"disable":True}}]},open(f'{c}/upgrade.json','w'))
    subprocess.Popen(a,stdout=open(f'{d}/out-{mode}.log','w'),stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'no_proxy':'*'})
