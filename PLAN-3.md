# Plan, part 3: closing the gaps (written 25 December 2026, after parts 1 and 2, before these runs)

A review of parts 1 and 2 found gaps. The largest: the question "what if one bank breaks the rule?" was tested on Besu, Polygon CDK Besu and Avalanche, but not on Rayls. This part is committed and pushed to GitHub before the runs.

**Test 9, Rayls between banks.** The local demo stack with all services, two banks, one Hub. (a) Enygma payments from Bank A to Bank B: at least five; record if they arrive and how long they take. (b) The operator freezes Bank B. Bank A pays Bank B, and Bank B pays Bank A: is each refused, and where? Do payments inside Bank B's own ledger still work? Unfreeze: do payments work again? (c) What does Bank A's ledger, Bank B's ledger and the Hub show of a payment, and can the operator's governance service read it?

**Test 10, Rayls between banks during an outage.** Stop the Hub for 30 s and send a payment from A to B: does it arrive after the Hub returns, and when? Three times. The same with Bank B's ledger stopped.

**Test 11, Besu recovery.** As Test 2 (two of four down, 30 s and 60 s, request timeout 4 s), but restart all four validators instead of the two failed ones. Three runs each. The Besu docs call this the quickest method.

**Test 12, Besu with the rule in the contract.** The set-up of Test 1 (Bank D has no allowlist), but the token contract itself checks a list. Send five token payments from an unlisted account through Bank D: do any move tokens?

**Test 13, repeats.** Prividium Core (reading and API outage) and Paladin (reading and operator outage): four more runs each, five in total.

**Rules.** The same as parts 1 and 2: keep failed runs, list changes, report results whichever way they go. If a Rayls result looks like a defect, it goes to the Rayls moderators first and this repository says only that a result is held back.
