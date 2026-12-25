# Plan: what happens to a permissioned EVM network when one bank breaks the rule or goes offline?

Written 25 December 2026, before the runs listed here. By Snatcher_27, for the Rail question
"Who offers permissioned EVM networks for banks?".

## What I already knew when I wrote this
One pilot ran first, on 25 December 2026 (08:37 to 08:41 UTC): a 4-validator Besu 26.12.0 QBFT network,
block period 2 s, request timeout 4 s. One validator down: blocks continued, longest gap 6 s. Two down for
about 22 s: the chain stopped for 157 s in total. The fourth validator was started before the chain recovered,
so that number is not clean. The pilot is kept apart from the results below.

## Set-up
Everything runs on one Linux machine in Docker with test keys. "Bank A to D" are four validators.
Besu 26.12.0, QBFT, block period 2 s, gas price 0. Rayls: the public demo stack from rayls-sovereign-cli
(commit c356f92), two members and a Private Network Hub, local public chain.

## Test 1. One bank's node does not apply the account allowlist (Besu)
Banks A, B and C list one account. Bank D has no allowlist.
- Send from an unlisted account through A, then through D. 5 transactions through D.
- Record for each: refused at submission, or the block, its proposer, and whether A, B and C hold that block.
- Control: all four nodes apply the list. Same steps.
- Reading: if a transaction sent through D is in a block that A, B and C also hold, the list did not bind the network.

## Test 2. Banks go offline (Besu)
- One of four down for 30 s, 3 runs: longest gap between blocks.
- Two of four down for 10, 30 and 60 s, 3 runs each, with request timeout 4 s, and again with 10 s
  (the value in Besu's own example). 18 runs. Only the same two nodes are stopped and restarted together.
- Record: chain-stopped time (last block before to first block after), and the time from restart to first block.
- A payment is submitted during the stop: does it confirm, and when?
- A run with no block 15 minutes after restart is recorded as "not recovered in 15 min".

## Test 3. A bank or the Hub goes offline (Rayls local demo)
- Stop the Hub: does Bank A's own ledger, and Bank B's, still confirm a transaction? 5 transactions each.
- Stop Bank B's ledger: does Bank A's still confirm? Then restart: does B confirm again?
- This does not compare recovery speed with Besu. Each demo ledger is a single node, so its own failure stops it.

## Test 4. Who can read a payment between two others
- Besu: Bank D reads a transfer from A to B, and both balances, from its own node.
- Rayls: ask Bank B's node and the Hub for a transaction made inside Bank A's ledger, and for the balance.

## Test 5. Same contract, no changes
One token contract, compiled once, deployed to Besu and to a Rayls ledger. Compare the deployed code and five calls.

## Extra, only if it runs in time
The allowlist check on an Avalanche L1, where the list is part of the chain's rules. If it does not run, I say so.

## Rules
- Every run is kept, including failed ones. Changes to this plan are listed in the README.
- Results are reported whichever way they come out. A possible security problem goes to a moderator, not into the article.
- One machine shows mechanisms, not production speed or security.
