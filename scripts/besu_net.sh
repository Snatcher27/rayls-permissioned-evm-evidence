#!/bin/bash
# besu_net.sh NAME BASEPORT TIMEOUT_S WORKDIR [allowlist nodes e.g. "1 2 3"]
# BESU_EXTRA adds options, @I becomes the node number.
# Four Besu validators on one machine. RPC = BASEPORT+1..4, p2p = BASEPORT+101..104
set -e; N=$1; P=$2; T=$3; W=$4; AL=$5; IMG=hyperledger/besu:26.12.0
rm -rf "$W/$N"; mkdir -p "$W/$N"; cd "$W/$N"
cat > cfg.json <<J
{"genesis":{"config":{"chainId":1337,"berlinBlock":0,"londonBlock":0,"shanghaiTime":0,"zeroBaseFee":true,"qbft":{"blockperiodseconds":2,"epochlength":30000,"requesttimeoutseconds":$T}},"nonce":"0x0","timestamp":"0x58ee40ba","gasLimit":"0x1fffffffffffff","difficulty":"0x1","mixHash":"0x63746963616c2062797a616e74696e65206661756c7420746f6c6572616e6365","coinbase":"0x0000000000000000000000000000000000000000","alloc":{"f39Fd6e51aad88F6F4ce6aB8827279cffFb92266":{"balance":"0xd3c21bcecceda1000000"},"70997970C51812dc3A010C7d01b50e0d17dc79C8":{"balance":"0xd3c21bcecceda1000000"}}},"blockchain":{"nodes":{"generate":true,"count":4}}}
J
docker run --rm -u 0 -v "$PWD":/w -w /w $IMG operator generate-blockchain-config --config-file=cfg.json --to=net --private-key-file-name=key >gen.log 2>&1 || true
i=0; EN=""; : > validators.txt
for d in net/keys/*; do i=$((i+1)); mkdir -p n$i; cp $d/key $d/key.pub n$i/; echo "$i $(basename $d)" >> validators.txt; EN="$EN\"enode://$(sed s/^0x// n$i/key.pub)@127.0.0.1:$((P+100+i))\","; done
[ $i = 4 ]
for i in 1 2 3 4; do echo "[${EN%,}]" > n$i/static-nodes.json; X=""
 if [[ " $AL " == *" $i "* ]]; then echo 'accounts-allowlist=["0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"]' > n$i/perm.toml; X="--permissions-accounts-config-file-enabled --permissions-accounts-config-file=/w/n$i/perm.toml"; fi
 docker rm -f $N-$i >/dev/null 2>&1 || true
 docker run -d --name $N-$i --network host -u 0 -e JAVA_OPTS=-Xmx512m -v "$PWD":/w $IMG --data-path=/w/n$i --genesis-file=/w/net/genesis.json --rpc-http-enabled --rpc-http-port=$((P+i)) --rpc-http-api=ETH,NET,WEB3,QBFT,TXPOOL,PERM --host-allowlist='*' --p2p-host=127.0.0.1 --p2p-port=$((P+100+i)) --min-gas-price=0 --logging=${BESU_LOG:-INFO} ${BESU_EXTRA//@I/$i} --engine-rpc-enabled=false --sync-mode=FULL --sync-min-peers=1 $X >/dev/null
done
