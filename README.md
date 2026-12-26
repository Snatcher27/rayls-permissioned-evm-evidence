# Permissioned EVM networks for banks: what happens when one bank breaks the rule or goes offline

Raw data, scripts and an offline checker for tests run on local networks on 25 December 2026, plus one live test on the Rayls public testnet on 26 December 2026. Author: Snatcher27 (Snatcher_27 in the Rayls Rail community program). This is my own work, not a Rayls Labs publication.

Full article: [Who offers permissioned EVM networks for banks?](https://medium.com/@Snatcher_27/who-offers-permissioned-evm-networks-for-banks-45e338b28f3c)

Rebuild every number below, offline, with only Python: `python3 check.py`

## Results

1. **One bank skips the list (Besu).** A, B and C refused the unlisted account every time. Through Bank D, 17 of 18 payments from that account confirmed. Each was in a block D proposed, and all four banks held that block. When all four nodes applied the list, D refused too.
2. **Two of four banks go offline (Besu).** No block was made in any of the 18 outages. The chain then stayed stopped longer than the outage itself: 30 to 243 seconds between blocks for outages of 10 to 60 seconds. With one bank down it never stopped for more than 6 seconds. Every payment sent during an outage confirmed later.
3. **The Hub or another bank goes offline (Rayls).** Payments inside Bank A's own ledger confirmed 5 of 5 with the Hub down and 5 of 5 with Bank B down.
4. **Who can read it.** On plain Besu, Bank D's node returned the sender, receiver, amount and both balances of Bank A's payment. On Rayls, a payment made inside Bank A's ledger was not found on Bank B's ledger or on the Hub.
5. **Same contract.** One compiled token gave the same deployed code, the same results and the same gas on Besu and on a Rayls ledger.
6. **Extra: the list inside the chain rules (Avalanche L1).** After Bank D changed its own rule file, A, B and C went on to block 5 and D stayed at block 1, refusing their blocks.
7. **Polygon CDK Besu (Besu layer only).** With the same allowlist file on every node, every node refused the unlisted account. With one validator missing the file, 5 of 5 payments confirmed through it. Polygon's runbook warns about exactly this and says to put the file on every node. With two of four validators down for 30 seconds, three times, the longest gap between blocks was 99 to 120 seconds. The chain recovered each time.
8. **Prividium Core.** Bank B and a caller with no login could not find Bank A's payment or read its balance. Bank A and the admin could. With the access API stopped, Bank A could not read or send, while the chain went on making blocks.
9. **Paladin.** The operator, Bank A and Bank B held the payment. Bank C did not. The shared chain showed no amount and neither bank's address. With Bank C down, A still paid B. With the operator (the token's notary) down, the payment waited and confirmed after the restart.

Outage runs from Test 2:

| Validators down | Request timeout | Down for | Runs | Longest gap between blocks | Restart to first new block |
|---|---|---|---|---|---|
| 1 of 4 | 4 s | 30 s | 3 | 6 s / 6 s / 6 s | 0.2 s / 1.5 s / 1.5 s |
| 2 of 4 | 4 s | 10 s | 3 | 46 s / 52 s / 95 s | 35.8 s / 40.9 s / 83.7 s |
| 2 of 4 | 4 s | 30 s | 3 | 98 s / 99 s / 101 s | 67.2 s / 68.9 s / 70.1 s |
| 2 of 4 | 4 s | 60 s | 3 | 192 s / 193 s / 193 s | 131.1 s / 131.8 s / 132.5 s |
| 2 of 4 | 10 s | 10 s | 3 | 30 s / 50 s / 50 s | 20.5 s / 39.6 s / 40.3 s |
| 2 of 4 | 10 s | 30 s | 3 | 113 s / 118 s / 124 s | 82.1 s / 88.4 s / 94.3 s |
| 2 of 4 | 10 s | 60 s | 3 | 141 s / 228 s / 243 s | 80.9 s / 168.3 s / 183.8 s |

**Also, live on the public testnet.** The contract-level version of Test 1 was run on the Rayls public testnet (chain 7295799) on 26 December 2026, where anyone can replay it. It was added after the three test plans. From an approved sender, a transfer to an address the operator had not approved was reverted by the chain itself (no balance moved); the same transfer went through once the address was approved. The deploy, the rejected transfer and the accepted transfer are in `data/live-testnet-rule.json`, each with a hash to check on [the explorer](https://testnet-explorer.rayls.com/tx/0xf5a1e62cb14fa67fb6d6fd4d147c82d6ba23370bd972fc4d15d4252a5a91e8e1).

## What each test does

| Test | Set-up | Script | Data |
|---|---|---|---|
| 1. One node without the allowlist | Four Besu 26.12.0 validators, QBFT, 2 s blocks. A, B and C list one account. D has no list. | `scripts/besu_net.sh`, `scripts/rule_break.py` | `data/rule-*.json` |
| 2. Outages | Same network, no list. One or two validators are killed, then started again together. A payment is sent during the outage. | `scripts/outage.py` | `data/outage-*.jsonl` |
| 3. A member or the Hub goes offline on Rayls | Local Rayls demo stack: two member ledgers and a Private Network Hub. | `scripts/rayls_down.py` | `data/rayls-down.json` |
| 4. Who can read a payment | Besu: read A's payment from D's node. Rayls: ask B's ledger and the Hub for a transaction made inside A's ledger. | `scripts/rayls_down.py` | `data/read-besu.json`, `data/rayls-down.json` |
| 5. Same contract, two ledgers | `contracts/BankToken.sol`, compiled once, deployed to Besu and to a Rayls member ledger. | `scripts/portability.py` | `data/portability.json` |
| Extra. The list inside the chain rules | Four local Avalanche L1 validators (subnet-evm v0.8.0). D's own upgrade file switches the list off at a set time. | `scripts/avax_net.py`, `scripts/avax_rule.py` | `data/avalanche-*` |
| 6. Polygon CDK Besu | Four validators and one RPC node, Besu 26.9.0, flags from [0xPolygon/cdk-besu](https://github.com/0xPolygon/cdk-besu). No Agglayer connection. | `scripts/cdk_net.sh`, `scripts/rule_break.py`, `scripts/outage.py` | `data/cdk-besu-*` |
| 7. Prividium Core | [matter-labs/prividium-core](https://github.com/matter-labs/prividium-core) in front of a local Besu network, its `besu` chain type. | `scripts/prividium_core.py` | `data/prividium-core.json` |
| 8. Paladin | Four [Paladin](https://github.com/LFDT-Paladin/paladin) nodes on one Besu network, with a Noto token. | `scripts/paladin_net.py`, `scripts/paladin_test.py` | `data/paladin.json` |
| Extra. The same rule, live on the public testnet | `contracts/ListedToken.json` deployed to the Rayls testnet (chain 7295799); an approved sender's transfer to an unapproved address, then the same transfer once approved. | `scripts/rule_live_testnet.py` | `data/live-testnet-rule.json` |

## Is the Test 1 result a Besu bug?

No. The [Besu documentation](https://github.com/besu-eth/besu-docs/blob/main/docs/private-networks/concepts/permissioning.md) says it directly: local permissioning "affects your node but not the rest of the network" and "Your rules are not enforced in blocks produced by other nodes." Besu removed its older contract-based permissioning in [version 25.6.0](https://github.com/besu-eth/besu/blob/main/CHANGELOG.md). For more complex rules, the docs point to writing a plugin. This test shows what the documented behaviour looks like on four nodes.

## Changes from the plan

`PLAN.md` was written before the runs and its SHA-256 was sent to the Rayls testnet at 09:22:05 UTC, [block 30191628](https://testnet-explorer.rayls.com/tx/0x3562fa78c1bd72a582d49153af66caeefa340f669459b0a785292f0c0c57f044), before the first run. It has not been edited since. What differs:

1. The first start (09:23 to 09:25 UTC) was thrown away. My genesis file lacked `zeroBaseFee`, so every zero-price payment was refused. Those files are in `data/discarded/`.
2. Test 1 was run four times, not once. In the first run Bank D's node lost its three peer connections after two blocks and its third payment did not confirm. I did not find the cause. The other three runs confirmed five of five.
3. During the Rayls runs, the bridge services of the demo stack were not running because of a port clash on my machine. The two ledgers and the Hub were. No payment between banks was tested here.
4. The Avalanche extra was run. My machine allows fewer open files than AvalancheGo asks for, so I rebuilt AvalancheGo v1.14.0 and subnet-evm v0.8.0 from source with that one start-up limit lowered to 19,000.
5. The first Avalanche run gave the four banks equal weight. The first block after D's change was not accepted within 12 seconds and had been accepted by a check about 40 seconds later. A second run gave D 10% of the weight. Both files are kept.
6. Tests 6 to 8 were added after the first results were known. Their plan is `PLAN-2.md`, committed before the runs but not sent to a chain.
7. Prividium Core ran in front of Besu, not a ZKsync chain. It supports both. I could not download the ZKsync node image from my machine, so nothing about zero-knowledge proofs was tested. I stopped the Besu node behind the API in place of a ZKsync sequencer.
8. Paladin used four nodes, not three. In my first set-up one node was both payer and notary, which muddied the result. My first two attempts also used SQLite, and payments sent from another node did not confirm. After I moved to Postgres, which Paladin's own devnet uses, they did. Those attempts are not counted. Their data files were overwritten by the next run, so `data/discarded/paladin-first-attempts.md` keeps the console output. Paladin's devnet uses Kubernetes, which does not run on my machine, so I wrote the node configuration by hand.

## Limits

- Tests 6 to 8 cover the public, open-source parts only. Not tested: Agglayer, Prividium's admin and user apps, and Kaleido's hosted platform. Paladin is an LF Decentralized Trust project whose [listed active maintainers](https://github.com/LFDT-Paladin/paladin/blob/main/MAINTAINERS.md) work at Kaleido, so Test 8 is a result about Paladin.
- The files for Tests 7 and 8 hold one run each. I ran the Test 7 reading steps more than once while fixing the script, and the file keeps the last run. In both designs somebody can see more than the members: the admin in Test 7, the operator in Test 8. That is by design, and it is where an auditor would look.
- One machine with four CPU cores. The networks shared it, and other work ran at the same time. The results show how each design behaves, not production speed.
- Few runs per setting. Recovery times vary a lot between runs, so every run is listed.
- Tests 2 and 3 are not a speed comparison. Each Rayls demo ledger is a single node. A production ledger or Hub needs its own redundancy, and a member whose own ledger stops is offline until it returns: Bank B confirmed 0 while it was down.
- With the Hub down, only payments inside a bank's own ledger were tested. Payments between banks need the Hub.
- "Bank B and the Hub could not find it" was checked with standard transaction and code lookups, not an attack.
- In the Avalanche test, D did not get to propose an unlisted payment, because its rule file already put it out of step with the others.
- Test accounts use the public Hardhat test keys, or throwaway keys made from a text label in the script (Tests 7 and 8). The networks were local and temporary, except for the live test, which used my own funded account on the Rayls public testnet.

## Versions

Besu 26.12.0 (`sha256:f8b997b49294793dde8b44cd7edc8b248f5f6ca27a1e990ea047578507128cea`). Rayls demo stack from rayls-sovereign-cli commit c356f92, ledger client 1.2.2 (`sha256:375b0f88a3bdcdcaeed130b369c8f5ab618a737ddbb4525693b95c7440d8f1e6`), Hub client Besu 24.1.2 as shipped in the demo. solc 0.8.28, EVM target Shanghai. AvalancheGo v1.14.0, subnet-evm v0.8.0. Tests 6 to 8: Besu 26.9.0 and 26.12.0, prividium-core commit 4f1347d, Paladin image `sha256:2ed4b235b5613cc873ee2d9a64152caafed38280a10e15d3bd0b241b9f3f82f9` (commit ad0c206).
