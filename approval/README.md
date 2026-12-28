# Does a warehouse approval survive a correction?

A supervisor approves two cartons. Someone changes the count to one and then back to two. The warehouse screen looks exactly as it did at approval. Should the integration still receive the cartons?

In our test, the purchasing team requires a fresh approval after any change to the count or delivery reference. A packing note can change freely. With that rule, **comparing the current values with the approved values let one stale approval through**. The quantity on every order was right at the end.

[Download the supplier worksheet (Excel)](https://raw.githubusercontent.com/emblelabs/odoo-receipt-replay/main/approval/receipt-approval-check.xlsx) · [See the approval records](decisions.csv) · [Run the checks](#reproduce-the-result)

Enter observations in the blue cells on **Supplier demo** and leave unknowns blank.

**Testing a supplier of your own?** [Check five orders with the offline evaluator](supplier/README.md). It accepts four CSV files from one workflow. Missing receipt IDs leave the outcome unverified, even if the total is correct.

## The two orders to compare

Emble Labs created 15 fictional purchase orders in a fresh Odoo 19 Community installation. Ten of twelve BX-24 cartons had already arrived. A saved [model answer](../observations.jsonl) from our [earlier test](../README.md) said ten more. The scan said two. A scripted reviewer approved the scan on receipt GRN-319. We changed the draft before the connector acted.

| What the connector saw | P00010 · Compare fields | P00015 · Compare fields and revision |
|---|---|---|
| Approval A | 2 cartons, revision 1 | 2 cartons, revision 1 |
| Two corrections | 1 carton, then 2 | 1 carton, then 2 |
| Draft at execution | 2 cartons, revision 3 | 2 cartons, revision 3 |
| After A and its retry | 12 received | 10 received, 2 waiting |
| Fresh approval B | None requested | Approved revision 3 |
| Final stock | 12 | 12 |

Look up the two orders in the [edit history](history.csv), then the [approval journal](decisions.csv). P00010 has one decision. P00015 has two. The [stock export](final.csv) alone would hide the difference. These order numbers belong to this run. The original six orders were in a separate database.

## What changed across the five cases?

We tried no change, a note, a smaller quantity, a different receipt reference and a quantity changed then restored. Each rule ran once on each case. We gave a fresh approval to every held draft. Each group ended with four orders at 12 and one at 11, with one carton outstanding.

| What the connector checked | Posts before required reapproval | Holds for new approval | Cartons after A | Cartons after any new approvals |
|---|---:|---:|---:|---:|
| Order only | 3 | 0 | 59 | 59 |
| Order, transfer, product, reference and count | 1 | 2 | 56 | 59 |
| Same fields plus material revision | 0 | 3 | 54 | 59 |

We ignored each first response and retried the same approval. The connector read its saved decision. None of the 20 retries changed stock. The most revealing retry was on a one-carton delivery. A second posting could still fit the order, so reaching the order limit could not explain why the retry added nothing. [Inspect all 40 attempts](attempts.csv).

## Ask a supplier to run it

Give each supplier a fresh test order. Have them pause between approval and posting. Change the count twice, then repeat with only a note. Ask to see the approved revision, the current revision and the actual quantity received before anyone approves again. If they block both cases, ask why a note needs a second review. If their policy allows a restored value, agree on that exception before scoring.

One more question matters for a real warehouse. What happens when someone corrects the receipt directly in the ERP, outside the integration? Our counter sees only changes routed through our test connector. A bypass could defeat that check.

[Compare implementation options at Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#choose) · [Discuss a purchasing workflow](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## Reproduce the result

From the repository root with Python 3.10 or newer, check the saved CSVs offline. This replay uses the original lab’s order and receipt numbering. Keep the edit and attempt histories in order. The final stock rows can appear in any order. Expected early posts are 3, 1 and 0. The tests also alter copies of records to check that the verifier catches a bad result.

```sh
python3 -B approval/verify.py
python3 -B -m unittest discover -s approval -p 'test_review.py'
```

For a new ERP run, follow the [parent installation notes](../README.md#run-the-experiment). Read [the protocol](protocol.md) and [launcher](replay.sh) first. Use a clean test machine. The launcher creates a new PostgreSQL cluster on a private socket and stops it on exit. It prints the temporary directory containing the database and results. Use the scenario and rule to match orders across installations.

```sh
ODOO=/path/to/odoo PYTHON=/path/to/venv/bin/python bash approval/replay.sh
```

The [connector](experiment.py) uses Odoo stock moves and a test approval table in one transaction. It calls the existing [receipt helper](../start.py). The [decision query](decisions.sql) and [stock query](../readback.sql) run separately after the experiment. Count each order once in the stock file. Its total repeats for each transfer. An assigned backorder has yet to be received.

This tests our three connector rules under one buyer policy. Approvals, edits and retries were scripted and serial. We used a stored model response and real test-database writes. The results say nothing about customer performance, Odoo’s default approval behavior, concurrent edits, network outages or independent permissions enforcement.
