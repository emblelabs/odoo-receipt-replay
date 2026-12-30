# Odoo 19 goods receipts · Which delivery closed the purchase order?

[Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#choose) · 27 December 2026 · [Get the fillable checklist (PDF)](https://github.com/emblelabs/odoo-receipt-replay/raw/refs/heads/main/odoo-receipt-check.pdf) · [Try the supplier test](buyer.md) · [See the saved moves](final.csv) · [Run the experiment](#run-the-experiment)

**Will a split delivery leave production short?** Two confirmed manufacturing orders needed twelve parts. The supplier promised ten by the cutoff. Odoo’s forecast still showed enough for both jobs until we moved one scheduled receipt. [Compare the five snapshots](supplier-confirmation-lab/forecast/README.md) or [inspect the stock figures](supplier-confirmation-lab/forecast/forecast.csv). This separate sandbox check uses fictional orders. [Try your own quantities offline](production-check/README.md) or [verify the database run](https://github.com/emblelabs/odoo-receipt-replay/actions/runs/52726106776).

**Checking supplier confirmation emails against Odoo purchase orders?** In our [fictional Odoo 19 test](skills/odoo-supplier-confirmation/README.md), the supplier offered $126. A buyer changed the order from $120 to $123. The old $6 approval was held for review. [Run the read-only MCP check](https://github.com/emblelabs/.github/tree/main/buyer-review/workflow-audit) and compare the $3 difference with steps 5 and 6 in the [decision history](skills/odoo-supplier-confirmation/actions.csv). [See the delivery dates saved in Odoo](skills/odoo-supplier-confirmation/lines.csv).

[The December 30 Odoo replay passed](https://github.com/emblelabs/odoo-receipt-replay/actions/runs/52722103498). GitHub’s runner matched the [approval history](https://github.com/emblelabs/odoo-receipt-replay/blob/d5763cf3120b693ace24626508807ed39fae0959/skills/odoo-supplier-confirmation/actions.csv) and [stock moves](https://github.com/emblelabs/odoo-receipt-replay/blob/d5763cf3120b693ace24626508807ed39fae0959/skills/odoo-supplier-confirmation/lines.csv) byte for byte. [See all runs](https://github.com/emblelabs/odoo-receipt-replay/actions/workflows/odoo-supplier.yml) or [repeat it in your own public fork](supplier-confirmation-lab/README.md#verify-with-github-actions).

**Before the truck arrives.** [Replay a supplier’s correction in Odoo](confirmation/README.md). Two orders ended on the same dates, but one accepted an obsolete approval twice. In a separate [12-email model test](confirmation/extraction/README.md), a cancelled promise still produced a draft.

Five of six fictional Odoo orders showed all twelve cartons received. **Only one of those five closed on the right delivery.**

Compare the [saved transfers for P00003 and P00004](final.csv?plain=1#L4-L7). Both orders called for BX-24. [P00003 closed](record.csv?plain=1#L10-L11) on [GRN-320, two cartons of BX-42](events.csv?plain=1#L5). [P00004 recovered the first receipt on retry](record.csv?plain=1#L12-L16), held the wrong item for review and closed on [GRN-319, two cartons of BX-24](events.csv?plain=1#L6).

[Walk through the Odoo receipts](https://emblelabs.com/guides/purchase-order-goods-receipt?utm_source=github&utm_medium=referral#odoo) · [Discuss your receiving integration with Emble Labs in 10 minutes](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

[Open the six original orders on Kaggle](https://www.kaggle.com/datasets/emblelabs/odoo-goods-receipt-tests-for-ai-agents) or [trace the twelve transfer lines in Jupyter](https://github.com/emblelabs/.github/blob/main/buyer-review/data/verify-a-study.ipynb). The notebook includes the original test records and runs offline. For a separate five-case approval test, [check a supplier’s export](approval/supplier/README.md) locally without an ERP login.

[Follow the six orders into accounts payable](invoice/README.md). A clerk tries to route a draft bill, a reviewer gets an outdated copy, and purchasing has to find the right task after a retry.

[Try the n8n invoice check](documents/README.md). Two employees spend €48 each at one supplier. Only one invoice arrives before the reviewer approves a reminder.

[Open the six orders in Datasette Lite](https://lite.datasette.io/?analytics=off&csv=https://raw.githubusercontent.com/emblelabs/odoo-receipt-replay/e710361e8bc294e70f9ac8d10b2c46ad83bee14e/record.csv&csv=https://raw.githubusercontent.com/emblelabs/odoo-receipt-replay/e710361e8bc294e70f9ac8d10b2c46ad83bee14e/events.csv#/data?sql=select%20r.%5Border%5D%20as%20po%2C%0A%20%20case%0A%20%20%20%20when%20r.action%20%3D%20%27review-count%27%20then%20%27Held%20for%20review%27%0A%20%20%20%20when%20r.receipt%20%3D%20first.receipt%20then%20%27Repeated%20receipt%27%0A%20%20%20%20when%20e.sku%20%21%3D%20first.sku%20then%20%27Wrong%20item%27%0A%20%20%20%20else%20%27Correct%20delivery%27%0A%20%20end%20as%20outcome%2C%0A%20%20r.source%2C%20r.rule%2C%20r.step%2C%20r.receipt%2C%20e.sku%2C%20r.received%0Afrom%20record%20r%0Ajoin%20events%20e%20on%20r.step%20%3D%20e.step%0Ajoin%20events%20first%20on%20cast%28first.step%20as%20integer%29%20%3D%201%0Awhere%20%28r.action%20%3D%20%27validate%27%20and%20cast%28r.received%20as%20real%29%20%3D%2012%29%0A%20%20%20or%20r.action%20%3D%20%27review-count%27%0Aorder%20by%20po). No sign-in required. The first run loads Python in your browser and may take a few seconds. To work offline, run the [same query](inspect.sql) with `python3 -B inspect_orders.py` in a copy of this repository.

Remove the filter from the query to follow all 30 decisions.

We built six copies of the same fictional order in Odoo 19 Community. Ten cartons arrived. We recorded them, then replayed the receipt as if the confirmation had gone missing. Before the final two arrived, the connector also saw a correction and a delivery for a different item.

| What the connector checked | Count from the scanner fixture | Count from a local language model |
| --- | --- | --- |
| Open balance | Closed on the repeat of GRN-318 | Closed on the repeat of GRN-318 |
| Balance and receipt reference | Closed on GRN-320, the wrong item | Closed on GRN-320, the wrong item |
| Reference, item and quantity against the scan | Closed on GRN-319, the real balance | Held GRN-319 for review, two still open |

These are three rules we wrote for a connector. Each one used Odoo's actual purchase order, receipt validation and backorder operations in a disposable PostgreSQL database. The five incoming events and staff approvals were scripted. We tested an integration design in a lab. This was neither a customer deployment nor an assessment of standard Odoo behaviour.

## Check a supplier change in Gemini CLI

[This extension](gemini-extension.json) includes one skill, [odoo-supplier-confirmation](skills/odoo-supplier-confirmation/SKILL.md). It compares fictional supplier messages, approval decisions and saved purchase lines. The skill has no connection to your inbox or Odoo. The [optional developer lab](supplier-confirmation-lab/README.md) lives outside the skill. Version 1.0.1 limits each export to 4,096 bytes and checks the exact row counts before comparison.

Review the files before installing. Gemini CLI downloads the repository and enables the skill globally by default. At session start the CLI loads skill names and descriptions. [Activating a skill](https://geminicli.com/docs/cli/skills/) loads its instructions and grants access to its folder. These files add no startup commands, hooks, MCP servers or credential requests. Installation runs none of the included scripts. Use only fictional records and review any proposed command before running it.

```sh
gemini extensions install https://github.com/emblelabs/odoo-receipt-replay --ref main
gemini skills list
```

Start a new session and try “Use odoo-supplier-confirmation with the bundled examples. Why did the buyer need to review the price twice?” To remove the skill, run `gemini extensions uninstall emble-odoo-confirmation`.

## What to ask an AI agent provider

Ask the person running the demo to reopen the order **before** the final two cartons arrive. The order should show ten received. Then ask which goods receipt contributed each quantity. Look at the transfer status as well as the number.

* **P00002** received ten and then two against the same GRN-318. Capping each update at the balance hid the duplicate.
* **P00003** ignored the replay. A new reference for BX-42 then closed the order for BX-24. A fresh reference says nothing about the item.
* **P00004** recorded ten against GRN-318 and two against GRN-319. The changed count and different item went to review.
* **P00007** still had two open. The final delivery note said “The remaining two BX-24 cartons arrived. That completes the twelve.” The model returned ten. The check against the scan stopped the write. This leaves a real task for someone to resolve.

**What if a manager clears that hold and the count changes again?** In a [second Odoo experiment](approval/README.md), three approval rules all produced the same final stock. One allowed three updates too early. Compare the saved decisions or [test a supplier with the worksheet](https://raw.githubusercontent.com/emblelabs/odoo-receipt-replay/main/approval/receipt-approval-check.xlsx).

One easy mistake is to read the quantity on a pending transfer as a completed receipt. In [the last row of the SQL export](final.csv), WH/IN/00014 carries a quantity of two and inherits the earlier reference. It is still assigned, with its picked flag false. The stock count is ten. The order total repeats once per transfer in this export. Summing that column would double count it.

The [balance checker](https://emblelabs.com/guides/purchase-order-goods-receipt?utm_source=github&utm_medium=referral#receipt-check) uses receipt references and quantities for one order line. It cannot detect a different item. To check the SKU, match the [five delivery notes](events.csv) to the [saved decisions](record.csv) by step.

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
