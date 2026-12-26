"""Live 'rule in the contract' test on the Rayls public testnet (chain 7295799).

Deploys contracts/ListedToken.json, then shows the chain itself rejecting a
transfer to an address the operator has not approved, and accepting the same
transfer once it is approved. Prints every transaction hash so the run can be
replayed and checked on https://testnet-explorer.rayls.com .

Run it yourself:
    export PUBLIC_CHAIN_PRIVATE_KEY=0x<your testnet key>   # a funded testnet account
    python3 scripts/rule_live_testnet.py

The key is read from the environment only and is never printed. Output is written
to data/live-testnet-rule.json. Needs: eth_account, eth_abi, eth_utils.
"""
import json, os, time, urllib.request
from eth_account import Account
from eth_utils import keccak, to_checksum_address
from eth_abi import encode as abi_encode

RPC = os.environ.get("RAYLS_TESTNET_RPC", "https://testnet-rpc.rayls.com/")
CHAIN = 7295799
EXPL = "https://testnet-explorer.rayls.com/tx/"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = json.load(open(os.path.join(HERE, "contracts", "ListedToken.json")))
BYTECODE = ART["bytecode"] if ART["bytecode"].startswith("0x") else "0x" + ART["bytecode"]

PK = os.environ["PUBLIC_CHAIN_PRIVATE_KEY"]
if not PK.startswith("0x"):
    PK = "0x" + PK
acct = Account.from_key(PK)           # key stays in memory, never printed
ME = acct.address
R = Account.create().address          # a fresh, unrelated recipient address
print(f"operator/sender : {ME}")
print(f"recipient (R)   : {R}")

_id = [0]
def rpc(method, params):
    _id[0] += 1
    body = json.dumps({"jsonrpc": "2.0", "id": _id[0], "method": method, "params": params}).encode()
    req = urllib.request.Request(RPC, data=body, headers={"Content-Type": "application/json", "User-Agent": "rule-live/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read())
    if "error" in d:
        raise RuntimeError(d["error"])
    return d["result"]

def gas_price():
    return int(rpc("eth_gasPrice", []), 16) * 12 // 10

def send(to, data, gas=None, label=""):
    nonce = int(rpc("eth_getTransactionCount", [ME, "pending"]), 16)
    tx = {"nonce": nonce, "gasPrice": gas_price(), "value": 0, "data": data, "chainId": CHAIN}
    if to:
        tx["to"] = to
    if gas is None:
        try:
            est = int(rpc("eth_estimateGas", [{"from": ME, **({"to": to} if to else {}), "data": data}]), 16)
            gas = est * 13 // 10
        except Exception:
            gas = 120000  # a reverting call: estimate fails, send with fixed gas so it mines as failed
    tx["gas"] = gas
    signed = acct.sign_transaction(tx)
    raw = signed.raw_transaction.hex()
    h = rpc("eth_sendRawTransaction", [raw if raw.startswith("0x") else "0x" + raw])
    rc = None
    for _ in range(90):
        rc = rpc("eth_getTransactionReceipt", [h])
        if rc:
            break
        time.sleep(2)
    status = int(rc["status"], 16) if rc else None
    ca = rc.get("contractAddress") if rc else None
    print(f"  [{label}] {h}  status={'OK' if status == 1 else 'REVERTED' if status == 0 else '?'}" + (f"  contract={ca}" if ca else ""))
    return {"label": label, "hash": h, "status": status, "contractAddress": ca, "explorer": EXPL + h}

def sel(sig):
    return "0x" + keccak(text=sig)[:4].hex()

def call(sig, types, args):
    return sel(sig) + abi_encode(types, args).hex()

out = {"chainId": CHAIN, "operator": ME, "recipient": R, "steps": []}
try:
    print("1) deploy ListedToken")
    s = send(None, BYTECODE, label="deploy"); out["steps"].append(s)
    if s["status"] != 1:
        raise SystemExit("deploy did not succeed; stopping")
    C = to_checksum_address(s["contractAddress"]); out["contract"] = C
    print("2) mint(operator, 1000)")
    out["steps"].append(send(C, call("mint(address,uint256)", ["address", "uint256"], [ME, 1000]), label="mint"))
    print("3) transfer(R, 100) while R is NOT approved -> expect on-chain revert")
    out["steps"].append(send(C, call("transfer(address,uint256)", ["address", "uint256"], [R, 100]), gas=120000, label="transfer-unapproved"))
    print("4) setApproved(R, true)")
    out["steps"].append(send(C, call("setApproved(address,bool)", ["address", "bool"], [R, True]), label="approve-R"))
    print("5) transfer(R, 100) now that R is approved -> expect success")
    out["steps"].append(send(C, call("transfer(address,uint256)", ["address", "uint256"], [R, 100]), label="transfer-approved"))
    def bal_of(a):
        return int(rpc("eth_call", [{"to": C, "data": call("balanceOf(address)", ["address"], [a])}, "latest"]), 16)
    out["final_balances"] = {"operator": bal_of(ME), "recipient": bal_of(R)}
    print(f"final balances: operator={out['final_balances']['operator']}  R={out['final_balances']['recipient']}")
finally:
    with open(os.path.join(HERE, "data", "live-testnet-rule.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("saved: data/live-testnet-rule.json")
