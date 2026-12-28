# Which Odoo vendor bill needs a second look?

[Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#choose) · 28 December 2026 · [Six draft bills](drafts.csv) · [Who routed each bill](attempts.csv)

Two suppliers each bill for 12 cartons of BX-24. Both purchase orders say 12 received. Open the [warehouse records](final.csv) and check the delivery that accounted for the last two cartons.

* **LAB-P00002** closed on GRN-320. The stock move says BX-24. The [scanner record](../events.csv) says BX-42. Purchasing gets a task to investigate.
* **LAB-P00003** closed on GRN-319. That scan says BX-24. No discrepancy task was needed.

Emble Labs built a test connector between receipt records and the purchasing team’s queue in Odoo 19 Community. **Four of the five apparent quantity matches used a repeated receipt or the wrong item.** The sixth bill claimed two more cartons than the order showed received. These are six deliberately difficult fictional cases. The fraction says nothing about error rates in ordinary purchasing.

[What if the invoice arrives during review?](../documents/README.md) Run the six draft records and a seventh purchase through a local n8n workflow.

## When to bring in an integration team

If your question is how to bill on quantities received, start with [Odoo’s purchase settings](https://www.odoo.com/documentation/19.0/applications/inventory_and_mrp/purchase/manage_deals/manage.html). If a scanner, an AI agent and the ERP disagree about the same delivery, ask an implementation firm to demonstrate which source it trusts and who can route the discrepancy.

Give each candidate a draft bill. Have a clerk outside the review group try to route it. Then change the quantity and ask the reviewer to act on the old copy. Finally, send the current request twice. In the purchasing user’s account, open the one remaining task and trace it to the version the reviewer saw. Ask for separate evidence of who can approve payment.

[Compare the original receipts](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#receipt-check) · [Discuss a workflow with Emble Labs in 10 minutes](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## What the records show

| Draft bill | Receiving rule and count source | Original order | Received of 12 billed | Purchasing task |
| --- | --- | --- | ---: | --- |
| LAB-P00001 | Balance, scan | P00002 | 12 | Repeated GRN-318 |
| LAB-P00002 | Reference, scan | P00003 | 12 | Wrong item on GRN-320 |
| LAB-P00003 | Item and count, scan | P00004 | 12 | None |
| LAB-P00004 | Balance, model | P00005 | 12 | Repeated GRN-318 |
| LAB-P00005 | Reference, model | P00006 | 12 | Wrong item on GRN-320 |
| LAB-P00006 | Item and count, model | P00007 | 10 | Two short in the ERP |

Odoo assigned fresh IDs. Match the [new receipt trace](record.csv) to the [original trace](../record.csv) by count source and rule. The model rows reuse four recorded replies from the original receiving test. The bill comparison itself uses fixed rules. We assumed receiving confirmed the first ten on GRN-318 after a recount and declined the proposed change to two. Another decision would require a different test.

We saved each vendor claim at 11 units, then changed it to 12. Both values were supplied by the exercise, regardless of the quantity Odoo would suggest. Our connector compared ordered, received and billed quantities and traced completed moves to scan references, items and counts. Replaying [the 24 attempts](attempts.csv) gives these results.

| Actor and copy presented | Connector decision | Total tasks after the step |
| --- | --- | ---: |
| Clerk, current | Six refusals on role | 0 |
| Reviewer, earlier quantity | Six refusals on version | 0 |
| Reviewer, current | Five routed, one clear | 5 |
| Reviewer, identical retry | Five existing tasks, one clear | 5 |

The [connector](experiment.py) runs as a service with scripted Odoo users. It checks group membership and a fingerprint of the bill reference, order, item, quantities, transfers and scan details. The [SQL log](attempts.sql) checks the role against the saved group membership. The [draft query](drafts.sql) links tasks to owners and versions. The purchasing user could read the five assigned tasks and their draft bills. Stock records stayed unchanged.

This checks sequential routing under a fixed group assignment. Real sign-in, simultaneous requests, price and tax changes, native three-way matching and payment controls remain outside the test. No bill was posted or paid. The mismatches came from the deliberately varied receiving rules. This exercise makes no claim about a defect in Odoo or a customer deployment.

## Check it locally

From the repository root with Python 3.10 or later, no ERP or credentials required.

```sh
python3 -B invoice/check.py
python3 -B invoice/test_invoices.py
```

The verifier rebuilds both quantity versions from the source records and checks all 24 decisions, membership, bill links, five task IDs and owners. The tests also change 19 fields one at a time to make sure contradictory exports fail. This is a consistency check. It cannot establish who created a file.

For a fresh run, use PostgreSQL 16 command-line tools and a prepared [Odoo 19 Community checkout](https://github.com/odoo/odoo/tree/8cbf39884b28b9f362c815fbfba4ff26229cde2f) with its Python dependencies. Run as a non-root user on a disposable machine.

```sh
ODOO=/absolute/path/to/odoo PYTHON=/absolute/path/to/venv/bin/python bash invoice/replay.sh
```

The script starts an isolated PostgreSQL cluster on a private Unix socket. It disables HTTP and cron, reconstructs six orders, creates draft bills and reads the saved tasks after each committed request. It compares stock before and after routing, stops the database on exit and leaves the printed temporary directory for inspection. Two clean runs produced identical copies of the four CSV exports on our system.
