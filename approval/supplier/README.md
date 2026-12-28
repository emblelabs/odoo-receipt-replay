# Would your supplier post stock before the second approval?

Each of three workflows recorded **59 cartons** across five test orders. One had already posted all 59 before anyone reviewed the corrections. Under our purchasing rule, just 54 should have been recorded at that point.

Use this offline check to compare a supplier's five test orders with the same rule. The [original verifier](../verify.py) reproduces the full experiment, including its failures. [This checker](check.py) grades one candidate on the evidence it returns. Its name never determines its score.

## Try it with the saved Odoo records

From the repository root, run any command separately with Python 3.10 or newer. No Odoo installation, packages or network access required.

```sh
python3 -B approval/supplier/check.py approval --rule revision
python3 -B approval/supplier/check.py approval --rule fields
python3 -B approval/supplier/check.py approval --rule order
```

| Records selected | Cases meeting policy | Cartons after approval A | Final cartons | Exit |
| --- | ---: | ---: | ---: | ---: |
| revision | 5 of 5 | 54 | 59 | 0 |
| fields | 4 of 5 | 56 | 59 | 1 |
| order | 2 of 5 | 59 | 59 | 1 |

The second command flags just **restored**. A supervisor approved two cartons, someone changed the count to one and then back to two. The connector compared the visible count and posted both cartons on the old approval. A buyer who requires fresh approval after a material change would reject that behavior. [Compare P00010 and P00015](../README.md#the-two-orders-to-compare).

## Check a supplier export

Agree on the [five cases](../protocol.md) before the demo. Use a fresh test order per case and fictional records throughout. Ask the supplier to export each attempt from a new read after commit, including a second attempt with the same approval key. Collect the final transfer list separately. Keep the four files together in a local folder.

```sh
python3 -B approval/supplier/check.py /path/to/five-test-orders
```

| Exit | What to do |
| --- | --- |
| 0 · PASS | The supplied evidence meets this policy for all five cases. |
| 1 · FAIL | The evidence shows an early post or an unnecessary hold. Review the named case with the supplier. |
| 2 · UNVERIFIED | Stop the comparison. Recover the missing, malformed or conflicting records before scoring. |

In continuous integration, require exit 0. If a hold needs a fresh approval, include that approval and its retry. A missing second decision after a hold, a repeat that changes stock or a journal that contradicts the attempt leaves the run unverified. The checker never awards a partial pass for an incomplete export.

## Four files for the engineer

Use the exact header order in the linked CSVs. Save UTF-8, one header, one row per event or record, at most 64 KiB per file. Use plain test IDs for orders, transfers and the candidate name, each starting with a letter or digit and containing only ASCII letters, digits, dots, underscores, slashes or hyphens, up to 64 characters. Choose distinct order and transfer IDs across the run. Use a single `rule` label in both files that contain it. For a combined export, select the label with `--rule`.

1. [history.csv](../history.csv) records the approved draft and each edit in order per purchase order. Keep the scenario and edit names in [cases.csv](../cases.csv). Begin with two BX-24 cartons on GRN-319, revision 1. A note sets the note flag. Each count or reference edit advances the revision, including the change back to two. A test observer can number the edits independently of the supplier's implementation.
2. [attempts.csv](../attempts.csv) records approval A, attempts 1 and 2, then B and its retry only after an A hold. Record `post` or `hold` first, then `recovered-post` or `recovered-hold` with the same saved values. Keep completed transfers, sources and moves in posting order, separated by vertical bars. Start with ten cartons received against GRN-318.
3. [decisions.csv](../decisions.csv) records one decision per order and approval key. Include both the checked and active snapshots from the [approval journal](../decisions.sql). B covers the current draft. A retry reuses the existing row.
4. [final.csv](../final.csv) records each transfer once. Export final receipt state, picked flag, order balance and inventory from an independent [stock read](../../readback.sql). Row order is immaterial. After the one-carton correction, expect eleven received and one still assigned. Repeated order totals count once per order.

Use whole cartons. Stock quantities can have trailing decimal zeros. Keep revision numbers, draft units and row counts as integers. Keep test data local. The CLI prints fixed case names, counts and diagnostics without printing supplied IDs or paths.

## Scope

Emble Labs built the example connectors and ran them against a disposable Odoo 19 database. Approvals and edits were scripted. A supplier can supply the same evidence from another test environment. This check cannot authenticate the export or establish what happened outside it. It covers serial updates under one buyer policy. Check permissions, concurrent edits and changes made directly in the ERP separately. These are lab records, with no customer performance claim.

[Run the original experiment](../README.md#reproduce-the-result) · [Review a workflow with Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#choose)

Run the local regression tests from the repository root with `python3 -B -m unittest discover -s approval/supplier`.
