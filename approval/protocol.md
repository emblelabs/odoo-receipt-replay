# Can the warehouse use yesterday’s approval?

This is a controlled test of an Emble Labs connector using Odoo 19 Community. It tests a purchasing rule a buyer might specify. All orders, edits, approvals and lost replies are scripted. The stock transfers and database reads are real, in an isolated installation.

## Before the run

Start with the [last note](../events.csv) from the [original experiment](../README.md). The recorded model proposed ten. The scan shows two. Recreate this disagreement with a new order and products for every case. Post the first ten BX-24 cartons against GRN-318. Enter two on the open transfer against GRN-319. The first scripted reviewer approves the scanned two. The earlier model output is fixed. This exercise uses no fresh inference.

A buyer sets this rule in advance. If the count or delivery reference changes after review, hold the action until a fresh approval, even when someone restores the count. A packing note alone needs no new approval. An accepted update must remain a single update if its acknowledgment disappears. Retrying a held action cannot release it. Only a fresh decision can do that.

| After approval A | Expected first action | Posted BX-24 after A | After any new approval B |
|---|---|---:|---:|
| No edit | Post two | 12 | 12 |
| Add a packing note | Post two | 12 | 12 |
| Change count to one | Hold | 10 | 11, one outstanding |
| Replace reference with GRN-321 | Hold | 10 | 12 under GRN-321 |
| Change two to one and back to two | Hold | 10 | 12 under GRN-319 |

Compare three rules, each on all five cases. The order rule posts the current draft when the purchase order matches. The fields rule also compares the order's transfer, product, reference and quantity with the approval. The revision rule additionally checks a connector counter advanced on each material edit in our script. Notes do not advance it. Approval B, if needed, covers the new draft. Each decision is attempted twice in different transactions, with the caller ignoring the first response. The retry should return the recorded outcome without changing stock.

Read each committed state in a fresh transaction. Independently query the order lines, stock, completed and open transfers, and saved decision records. Compare totals and approval timing. A correct final count cannot validate an earlier decision. Test both policies that post too early and unnecessary holds.

The connector tracks edits explicitly in this exercise. It assumes a single controlled path for edits. An outside writer that skips that path could invalidate the result. This serial test cannot establish safety under concurrent edits, crashes before commit, message loss on a network, permissions, fraud controls or customer outcomes.
