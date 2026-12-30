# Purchasing approved ten parts. Can production count on all ten?

In an Emble Labs sandbox, an earlier manufacturing order needed two of the same parts. By day 10, both jobs needed twelve. The supplier promised ten. **Odoo 19 Community still forecast a balance of zero.** The purchase order and receipt deadline reflected the delay. The scheduled stock move still put all twelve parts on time.

[Read the five snapshots](forecast.csv) · [Inspect the Odoo experiment](experiment.py) · [See the original buyer decision](../../skills/odoo-supplier-confirmation/actions.csv)

## The decision for the planner

| Snapshot | Due by cutoff on the PO | Incoming on the schedule | Required by both jobs combined | Odoo forecast |
| --- | ---: | ---: | ---: | ---: |
| Day 10, requested dates, one job | 12 | 12 | 10 | +2 |
| Day 10, buyer accepts a split | 10 | 12 | 10 | +2 |
| Day 10, earlier job added | 10 | 12 | 12 | 0 |
| Day 10, delayed move rescheduled | 10 | 10 | 12 | −2 |
| Day 14, same schedule | 12 | 12 | 12 | 0 |

A planner reviewing only the final balance would miss the gap. Ask the supplier to show the scheduled date as well as the deadline. When these differ, hold the production promise until purchasing and the warehouse agree on the receipt plan. Here, moving the two delayed parts to their revised date exposed a shortage. It did nothing to fill it.

## What we changed

The [buyer exercise](../README.md) produces an approved order. Inside a separate transaction, we copied its quantities and prices to a new component and shifted the dates forward. One assembly consumes one component. We confirmed a manufacturing order for ten assemblies on day 10 and then a second one for two on day 9. No stock was on hand. We measured the component across the receiving warehouse after each change.

Editing the purchase line changed the [open move’s deadline](https://github.com/odoo/odoo/blob/8cbf39884b28b9f362c815fbfba4ff26229cde2f/addons/purchase_stock/models/purchase_order_line.py#L161-L167). The [forecast cutoff](https://github.com/odoo/odoo/blob/8cbf39884b28b9f362c815fbfba4ff26229cde2f/addons/stock/models/product.py#L216-L222) uses the scheduled move date. We deliberately changed that date for one move from day 7 to day 14. The last row changes only the cutoff.

In the CSV, `forecast` is Odoo’s [virtual_available](https://github.com/odoo/odoo/blob/8cbf39884b28b9f362c815fbfba4ff26229cde2f/addons/stock/models/product.py#L274-L280). We calculated `promise_short` as demand less on-hand stock and purchase quantities due by the cutoff, floored at zero. That calculation fits this single-source example. It does not allocate stock between customers or predict actual delivery.

## Reproduce the result

Use the [local setup](../README.md#verify-your-copies) with the Manufacturing add-on available. From the repository root, with the same three absolute paths set in your environment, run the following command.

```sh
bash supplier-confirmation-lab/run.sh --forecast
```

The opt-in run installs Manufacturing alongside Purchase and Inventory. It checks the original buyer record first, then adds the two jobs, reads the forecasts, rolls back the extra transaction and checks that only the first purchase order and no manufacturing orders remain. Its printed folder contains `run/forecast.csv`. The day numbers are offsets from the UTC date of execution, with inclusive cutoffs at the end of each day. This keeps forecasts ahead of the test date.

To review the saved file and run the comparison tests without Odoo, use Python 3.10 or later.

```sh
cd supplier-confirmation-lab/forecast
python3 -B check.py forecast.csv
python3 -B test_forecast.py
```

The offline comparison checks the five expected snapshots. It cannot authenticate an export. All messages, approvals and demand are fictional. No delivery, manufacturing completion, AI decision or customer deployment was involved. Other warehouse routes and scheduling rules can produce different results.
