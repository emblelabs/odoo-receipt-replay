# Which delivery closed the order?

Emble Labs · 27 December 2026 · Planned replay

Use five sequential, fictional warehouse events for a single order of twelve BX-24 cartons. Each has a reference, a scanner line (SKU and units) and a written note. No third-party data. In step 1 we treat the confirmation as lost after saving. Step 2 retries the identical request. Step 3 changes the quantity under the old reference. Step 4 belongs to another item. Step 5 is the actual second delivery.

**Desired state** after each event in order, as observed from newly read records.

* Cumulative BX-24 stock and quantity received on the purchase order should both read 10, 10, 10, 10, 12. The open transfer should show 2, 2, 2, 2, 0. BX-42 should stay at zero.
* The completed moves should be ten units against GRN-318 and finally two against GRN-319. Recover the first result on an exact repeat. Flag changed contents for review. Keep the wrong item off the order.

**Input.** Ask Qwen3-0.6B Q8_0 for the count in each distinct note once with no history. The only choices are ten, two and unknown. Do not send scanner or order fields to the model. Keep the raw replies. Supply step 2 with the exact first reply to mimic message redelivery. Compare with a separate control using the scanner quantity instead. Neither source has authority to edit stock on its own.

**Run.** Use a separate order and fresh products per policy and source, six runs in total in a disposable Odoo 19 Community database. All policies hold an unavailable count and refuse to post to a closed order. For this exercise the operator's validation action is scripted. Compare three connector designs in order.

1. Apply the smaller of the proposed count and the open balance. Ignore receipt number and scanned SKU.
2. Skip a reference already present on a completed transfer. Otherwise apply the same quantity rule. This omits the content check.
3. Check the completed reference against the SKU, scanner quantity and proposed count. Distinguish unchanged replays from corrections. For a new reference require the order SKU, agreement with the scan and a quantity within balance. Stop exceptions for review.

Check the saved source of the closing move, quantities after each event, open demand, other product, closed and pending transfers. Commit and re-read independently. Test a replay in a fresh database. No concurrency, real approval service, carrier, bill, payment, physical delivery or customer outcome. The references are unique to this fixture within each order. A correction must be resolved separately. This is an experiment in connector policies, not a test of Odoo's defaults.
