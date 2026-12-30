# Can we start both jobs on time?

[Download the offline production check](https://github.com/emblelabs/odoo-receipt-replay/releases/download/odoo-forecast-v1/emble-odoo-production-check.html) · [Read the Odoo 19 experiment](../supplier-confirmation-lab/forecast/README.md) · [Verify the run](https://github.com/emblelabs/odoo-receipt-replay/actions/runs/52726106776)

Open the HTML file in a browser. No Odoo installation, account or connection is required. The page starts with two fictional manufacturing orders competing for the same component. The warehouse expects twelve parts. The supplier promises only ten by the cutoff.

1. **Compare the two bars.** The schedule covers both jobs exactly. The striped segment shows what would be missing if only the promised quantity arrived.
2. **Select “Receipt rescheduled”.** The forecast now exposes the same two-part shortage. Fixing a date changes the plan but adds no inventory.
3. **Select “Later cutoff”.** The delayed delivery covers both orders by day 14. This does not show that the day 9 and 10 deadlines were met.

## Try a purchasing scenario

Change any field. Count only incoming quantities still open and due to **arrive** by your cutoff. A dispatch date alone is insufficient. Include all confirmed demand in the same units. If you lack a promised arrival quantity, leave it blank until you have one. Zero means you expect nothing.

The first balance adds scheduled receipts to stock on hand and subtracts demand. The second substitutes the supplier's promised receipts for the same orders. This simple calculation assumes one component, one warehouse and no other transactions. It cannot account for allocation priorities, routes or changes within the interval. It does not access a live ERP. The page makes no requests while you work. Following a source or booking link opens the corresponding website without the input values.

## Check the numbers

From the repository root, run `python3 -B production-check/verify.py` to compare all five presets with the [saved CSV](../supplier-confirmation-lab/forecast/forecast.csv). To reproduce the underlying forecasts, follow the [database instructions](../supplier-confirmation-lab/forecast/README.md#reproduce-the-result).

Emble Labs built this purchasing example with fictional records. [Walk through the supplier decision with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral&utm_campaign=odoo_forecast).
