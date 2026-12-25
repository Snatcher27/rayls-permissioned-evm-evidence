# Plan, part 2: three more providers (written 25 December 2026, after part 1, before these runs)

Part 1 is in `PLAN.md` and is unchanged. This part was added after its results were known. It is committed to git before the runs and is not hashed on a chain.

**What can be tested from public code**
- Polygon CDK Besu: the Besu layer, following Polygon's public runbook `0xPolygon/cdk-besu`. The Agglayer connection needs Sepolia, a prover account and a Polygon registration, so it is not tested.
- ZKsync Prividium: `matter-labs/prividium-core`, the open-source access layer. The full local product needs private images from Matter Labs, so the panels and paid parts are not tested.
- Kaleido: the hosted platform needs an account. Its open-source privacy engine Paladin (now an LF Decentralized Trust project) can be run locally. A result here is about Paladin, not about Kaleido's hosted service.

**Test 6, Polygon CDK Besu.** Four validators and one RPC node, Besu 26.9.0, runbook flags, account allowlist. (a) the same file on every node: send from an unlisted account through each node. (b) one validator without the file: send five payments through it. Record as in Test 1. (c) two of four validators down for 30 s, three times.

**Test 7, Prividium Core.** One chain, one access API, two bank users and an admin. User A makes a payment. Ask for that transaction and for A's balance as A, as B, and with no login. Ask B to send a payment signed by A. Stop the access API: can users still read or send? Stop the sequencer: same question.

**Test 8, Paladin.** Three nodes, three Besu nodes. A private token transfer between a user on node 1 and a user on node 2. Ask node 3 for it, and read what the shared chain shows. Then stop node 3: does a transfer between nodes 1 and 2 still complete? Stop the node that holds the notary: does it?

**Rules.** The same as part 1: keep failed runs, list changes, report results whichever way they go.
