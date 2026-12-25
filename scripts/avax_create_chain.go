package main
import ("context";"fmt";"log";"os";"strings";"time"
 "github.com/ava-labs/avalanchego/genesis";"github.com/ava-labs/avalanchego/ids";"github.com/ava-labs/avalanchego/vms/platformvm/txs"
 "github.com/ava-labs/avalanchego/vms/secp256k1fx";"github.com/ava-labs/avalanchego/wallet/subnet/primary")
func main(){ // usage: l1demo URI genesis.json nodeID...
 uri:=os.Args[1]; g,err:=os.ReadFile(os.Args[2]); ck(err); ctx:=context.Background(); kc:=secp256k1fx.NewKeychain(genesis.EWOQKey)
 w,err:=primary.MakePWallet(ctx,uri,kc,primary.WalletConfig{}); ck(err)
 s,err:=w.IssueCreateSubnetTx(&secp256k1fx.OutputOwners{Threshold:1,Addrs:[]ids.ShortID{genesis.EWOQKey.Address()}}); ck(err)
 w,err=primary.MakePWallet(ctx,uri,kc,primary.WalletConfig{SubnetIDs:[]ids.ID{s.ID()}}); ck(err)
 for _,n:=range os.Args[3:]{ var wt uint64; p:=strings.Split(n,":"); fmt.Sscan(p[1],&wt); id,err:=ids.NodeIDFromString(p[0]); ck(err)
  _,err=w.IssueAddSubnetValidatorTx(&txs.SubnetValidator{Validator:txs.Validator{NodeID:id,Start:uint64(time.Now().Unix()),End:uint64(time.Now().Add(72*time.Hour).Unix()),Wght:wt},Subnet:s.ID()}); ck(err)}
 vm,err:=ids.FromString("srEXiWaHuhNyGwPUi444Tu47ZEDwxTWrbQiuD7FmgSAQ6X7Dy"); ck(err)
 c,err:=w.IssueCreateChainTx(s.ID(),g,vm,nil,"bankdemo"); ck(err)
 fmt.Println(s.ID(),c.ID())}
func ck(e error){if e!=nil{log.Fatal(e)}}
