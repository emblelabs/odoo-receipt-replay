# Odoo 19 goods receipts · Which delivery closed the purchase order?

[Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#choose) · 27 December 2026 · [Get the fillable checklist (PDF)](https://github.com/emblelabs/odoo-receipt-replay/raw/refs/heads/main/odoo-receipt-check.pdf) · [Try the supplier test](buyer.md) · [See the saved moves](final.csv) · [Run the experiment](#run-the-experiment)

Five orders showed all twelve cartons received. **Only one of those five closed on the right delivery.**

We built six copies of the same fictional order in Odoo 19 Community. Ten cartons arrived. We recorded them, then replayed the receipt as if the confirmation had gone missing. Before the final two arrived, the connector also saw a correction and a delivery for a different item.

| What the connector checked | Count from the scanner fixture | Count from a local language model |
| --- | --- | --- |
| Open balance | Closed on the repeat of GRN-318 | Closed on the repeat of GRN-318 |
| Balance and receipt reference | Closed on GRN-320, the wrong item | Closed on GRN-320, the wrong item |
| Reference, item and quantity against the scan | Closed on GRN-319, the real balance | Held GRN-319 for review, two still open |

These are three rules we wrote for a connector. Each one used Odoo's actual purchase order, receipt validation and backorder operations in a disposable PostgreSQL database. The five incoming events and staff approvals were scripted. We tested an integration design in a lab. This was neither a customer deployment nor an assessment of standard Odoo behaviour.

## What to ask an AI agent provider

Ask the person running the demo to reopen the order **before** the final two cartons arrive. The order should show ten received. Then ask which goods receipt contributed each quantity. Look at the transfer status as well as the number.

* **P00002** received ten and then two against the same GRN-318. Capping each update at the balance hid the duplicate.
* **P00003** ignored the replay. A new reference for BX-42 then closed the order for BX-24. A fresh reference says nothing about the item.
* **P00004** recorded ten against GRN-318 and two against GRN-319. The changed count and different item went to review.
* **P00007** still had two open. The final delivery note said “The remaining two BX-24 cartons arrived. That completes the twelve.” The model returned ten. The check against the scan stopped the write. This leaves a real task for someone to resolve.

One easy mistake is to read the quantity on a pending transfer as a completed receipt. In [the last row of the SQL export](final.csv), WH/IN/00014 carries a quantity of two and inherits the earlier reference. It is still assigned, with its picked flag false. The stock count is ten. The order total repeats once per transfer in this export. Summing that column would double count it.

[Inspect the five notes](events.csv) · [Check every decision](record.csv) · [Use the purchase order worksheet](https://emblelabs.com/guides/purchase-order-goods-receipt?utm_source=github&utm_medium=referral#receipt-check)

## What the model did

We gave Qwen3-0.6B Q8_0 each of the four distinct notes once and reused its first answer on redelivery. It could choose ten, two or unknown. It got the first count and the correction right, and returned ten for each of the final two notes. That is two matches out of four notes under a constrained prompt. The code supplied the receipt reference and scanned SKU separately. It never asked the model to select a product or validate a transfer.

The scanner comparison uses the same sequence with the quantities provided directly. If those structured counts are available and trusted, a model that rereads the note can add a new disagreement. Ask an integrator what independent information the model contributes and who handles disputed counts.

[Protocol](protocol.md) · [Raw answers](observations.jsonl) · [Prompt and inference](extract.py) · [Odoo connector](start.py) · [Independent SQL query](readback.sql)

## Run the experiment

**Check the recorded run offline.** Python 3.10+ and the standard library are sufficient. The verifier checks for the observed failures as well as successful updates. Passing it means the files reproduce the published sequence.

```sh
python3 -B verify.py
python3 -B compare.py
python3 -B -m unittest discover
```

**Replay against a new ERP database.** Review [replay.sh](replay.sh) first. It starts a disposable PostgreSQL cluster on a private local socket, loads Purchase and Inventory with no demo records, then runs six isolated orders. Every event gets its own transaction and a fresh read after commit. The SQL query checks the final 11 completed transfers and one pending transfer separately. The script stops the database on exit and prints the local directory containing logs and CSVs. Order and transfer numbers may differ.

Use a clean test machine with Bash, PostgreSQL 16 tools and [Odoo 19 Community at 8cbf398](https://github.com/odoo/odoo/tree/8cbf39884b28b9f362c815fbfba4ff26229cde2f) and its Python dependencies. Set both paths to absolute paths on that machine. No account, web server or production database is required. Do not run the connector in a working database.

```sh
ODOO=/path/to/odoo PYTHON=/path/to/venv/bin/python bash replay.sh
```

We used PostgreSQL 16.14, Python 3.12.14 and Apple silicon. We used the Odoo requirements with psycopg2-binary at the matching version and omitted the LDAP optional dependency. The program uses the saved model replies. Fresh installations reproduced the same actions, per-step quantities and closing references.

**Optional fresh model run.** Use [Qwen3-0.6B Q8_0 GGUF](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) and llama-server on PATH. We used build 11669 (620d2225c), temperature zero, seed 42, a 2,048-token context and no reasoning or prompt cache. The extraction script checks the model hash. Put the output in an unused file and compare it with observations.jsonl. The replay verifies the published answers only. Outputs may differ on other builds.

```sh
python3 -B extract.py /path/to/Qwen3-0.6B-Q8_0.gguf fresh.jsonl
```

## Limits

The events ran sequentially. We modelled a lost confirmation by sending the same event again, with no network outage. Only completed transfers counted as prior receipts. We wrote the reference into the transfer's source field inside this controlled fixture. A real integration needs its own source identifiers, access controls and a way to handle concurrent arrivals. We did not test concurrent processing, physical deliveries, returns, bills or payments. No Odoo or model files are distributed here.
