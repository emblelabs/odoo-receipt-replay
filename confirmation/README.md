# Which version did purchasing approve?

Emble Labs · Odoo 19 Community · December 29, 2026

Both orders finish with ten units due on January 8 and two on January 15. Only the [history at step 7](trace.csv) shows that the first connector put a superseded delivery date back into the order. A later retry erased the visible difference.

**What if the supplier revision is current but the PO changed?** [Try a different approval test](../skills/odoo-supplier-confirmation/README.md) with four supplier emails and a buyer who edits the price during review.

## A buyer's test

Request twelve units on January 8, 2027. The January 11 build needs ten. Start with no stock or other supply. A supplier confirms eight on time and four a week later, then corrects that split to ten and two. Send the earlier confirmation again and try to approve it, both before and after accepting the correction. Finish by repeating the current confirmation and approval.

| What purchasing sees | Match the order | Require the current revision |
| --- | --- | --- |
| Step 4. Approve the original after the correction arrived | Eight due in time, two short | Approval blocked. Review still open |
| Step 5. Approve the correction | Ten due in time | Ten due in time |
| Step 7. Approve the old split again | Back to eight | Still ten |
| Step 9. Retry the current approval | Back to ten | Already applied |
| Schedule applications including retries | 4 | 1 |
| Obsolete approvals applied | 2 | 0 |
| Units physically received | 0 | 0 |

Open the [nine scripted events](events.csv), [18 committed states](trace.csv) and [final purchase lines and stock move deadlines](final.csv). Blank approval, shortage and late fields mean purchasing has not accepted a promise. The first twelve units on the order are the requested plan. In the final plan two units are still due after the requested date even though ten cover the build on paper.

Odoo already [updates deadlines on open stock moves](https://github.com/odoo/odoo/blob/8cbf39884b28b9f362c815fbfba4ff26229cde2f/addons/purchase_stock/models/purchase_order_line.py#L101-L107) when a buyer edits the planned date. If buyers make those edits themselves and can see the latest confirmation, start there. If email replays or delayed approvals can reverse those edits, ask an integrator to run both sequences. Require the intermediate records and the final state.

**Can the model read the original email?** The [separate email trial](extraction/README.md) includes a corrected promise and an explicitly withdrawn one. Check these before granting permission to propose dates.

## Check the saved files

Use Python 3.10 or later. No ERP login or network is needed.

```sh
python3 -B check.py
python3 -B test_check.py
```

## Run a fresh Odoo sandbox

Use an unprivileged shell, an installed Odoo 19 Community checkout with Python dependencies, and the PostgreSQL 16 binaries on PATH. We used Odoo commit 8cbf39884b28b9f362c815fbfba4ff26229cde2f, Python 3.12 and no demo data. Run this only in a disposable environment.

```sh
ODOO=/absolute/path/to/odoo PYTHON=/absolute/path/to/venv/bin/python bash replay.sh
```

The runner creates a private temporary PostgreSQL cluster on a local socket. It initializes purchase_stock, runs [the connector comparison](experiment.py), and uses a separate psql connection for [the final check](readback.sql). The runner stops its cluster and prints the temporary output path. The lab and its test database remain there for inspection. Numeric IDs can vary. The two orders are isolated. Identifiers from the other studies have no relation to these records.

## Boundaries

We built both comparison rules. Each applies a scripted buyer decision to three existing order lines of eight, two and two units. A review is a local Odoo activity. The version rule keeps the highest supplier revision and checks the split against the stored offer. The schedule changes are Odoo writes. The build requirement and offers live in test tables. Build risk is calculated from the committed purchase lines. No manufacturing job was scheduled. No shipment was made or supplier contacted.

These are two fictional orders, one writer and a fixed sequence. This is neither a native Odoo failure nor a customer deployment. It does not test concurrent approvals, partial receipts, real authorization, message extraction or stock availability. The separate model experiment cannot change these orders.

[Inspect the workflow](https://emblelabs.com/tools/handoff-audit?utm_source=github&utm_medium=referral#supply) · [Discuss a pilot with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
