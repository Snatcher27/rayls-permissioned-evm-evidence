# Paladin: two attempts not counted

`paladin_test.py` writes to one file, so the next run replaced the data files of these attempts. This is copied from the console output, 25 December 2026. Both used SQLite as the node database.

## Attempt 1: three nodes, node 1 was both payer and notary

| Step | Result |
| --- | --- |
| Mint 1000000 to Bank A | confirmed, 0.9 s |
| A (node 1) pays B (node 2) 432123 | confirmed, 2.1 s, tx `0x4072dc629fec8adb60de055e3c9c16589bcc591a8d3c73c9af0d8d6ba9e70f24` |
| Payment on node 1 / node 2 / node 3 | yes / yes / no |
| Shared chain | amount not visible, payee address not visible, payer address visible (the payer was also the notary, which submits the transaction) |
| Node 3 stopped, A pays B | confirmed, 0.6 s |
| All up, B (node 2) pays C (node 3) | not confirmed in 30 s |
| Notary node stopped, B pays C | not confirmed in 40 s |

The balance question failed on every node because my script described the function wrongly.

## Attempt 2: four nodes, separate operator

| Step | Result |
| --- | --- |
| Mint 1000000 to Bank A | confirmed, 1.2 s |
| Bank A (node 2) pays Bank B (node 3) 432123, all up | not confirmed in 30 s |

The next attempt used Postgres and the same test, and the payment confirmed in 0.9 s. I did not look further into the cause.
