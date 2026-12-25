"""Test 8 set-up: four Paladin nodes (operator, Banks A, B, C) on one Besu network, without Kubernetes.
Needs Postgres on 127.0.0.1:55433 with databases node1 to node4 (Paladin's own devnet also uses Postgres).
usage: paladin_net.py WORKDIR BESU_BASEPORT WS_BASEPORT contracts.json"""
import sys,os,json,subprocess,time
from banktoken import send,a1,rpc
from eth_abi import encode
from eth_utils import keccak
W,P,WS,CJ=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),json.load(open(sys.argv[4])); os.makedirs(W,exist_ok=True)
def dep(code,gas=9_000_000):
    rc,e,_=send(P+1,a1,None,code,gas=gas); assert rc and rc['status']=='0x1',(e,rc); return rc['contractAddress']
impl=dep(CJ['noto']); fac=dep(CJ['factory']); init=keccak(text='initialize(address)')[:4]+encode(['address'],[impl])
prox=dep(CJ['proxy']+encode(['address','bytes'],[fac,init]).hex()); print('noto factory',prox)
def sh(*a): subprocess.run(a,check=True,capture_output=True)
IMG='lfdecentralizedtrust/paladin:latest'; ent={}
for i in (1,2,3,4):
    d=f'{W}/node{i}'; os.makedirs(d,exist_ok=True)
    sh('openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','30','-keyout',f'{d}/tls.key','-out',f'{d}/tls.crt','-subj',f'/CN=node{i}','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1'); sh('chmod','644',f'{d}/tls.key')
    ent[f'node{i}']=dict(properties={'transport.grpc':json.dumps(dict(endpoint=f'dns:///localhost:{9300+i}',issuers=open(f'{d}/tls.crt').read()))})
for i in (1,2,3,4):
    d=f'{W}/node{i}'
    json.dump({'nodeName':f'node{i}','log':{'level':'info'},'db':{'type':'postgres','postgres':{'dsn':f'postgres://postgres:postgres@127.0.0.1:55433/node{i}?sslmode=disable','autoMigrate':True,'migrationsDir':'/app/db/migrations/postgres'}},
     'blockchain':{'http':{'url':f'http://127.0.0.1:{P+i}'},'ws':{'url':f'ws://127.0.0.1:{WS+i}'}},'rpcServer':{'http':{'port':9410+i,'address':'127.0.0.1'},'ws':{'port':9420+i,'address':'127.0.0.1'}},
     'metricsServer':{'enabled':False},'debugServer':{'enabled':False},
     'wallets':[{'name':'w','signerType':'embedded','keySelector':'.*','signer':{'keyDerivation':{'type':'bip32','seedKey':{'name':'seed'}},'keyStore':{'type':'static','static':{'keys':{'seed':{'encoding':'hex','inline':keccak(text=f'rayls-permissioned-evm-evidence paladin node{i} throwaway').hex()}}}}}}],
     'domains':{'noto':{'plugin':{'type':'c-shared','library':'/app/domains/libnoto.so'},'config':{'factoryVersion':2},'registryAddress':prox}},
     'registries':{'reg':{'plugin':{'type':'c-shared','library':'/app/registries/libstatic.so'},'config':{'entries':ent}}},
     'transports':{'grpc':{'plugin':{'type':'c-shared','library':'/app/transports/libgrpc.so'},'config':{'port':9300+i,'address':'127.0.0.1','externalHostname':'localhost','tls':{'enabled':True,'clientAuth':True,'certFile':'/w/tls.crt','keyFile':'/w/tls.key'},'directCertVerification':True}}}},open(f'{d}/config.yaml','w'),indent=1)
    subprocess.run(['docker','rm','-f',f'paladin-{i}'],capture_output=True)
    sh('docker','run','-d','--name',f'paladin-{i}','--network','host','-u','0','-v',f'{d}:/w',IMG,'/w/config.yaml','engine')
