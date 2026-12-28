# Which employee is missing an invoice?

Two people spend €48 each at the same supplier. One invoice arrives. **The first transaction on the statement belongs to the person whose invoice is still missing.** A rule that looks for a single file with the right company, supplier, currency and amount suggests D3 for both purchases.

[Download the exercise](https://raw.githubusercontent.com/emblelabs/odoo-receipt-replay/main/documents/invoice-check.zip) · [Inspect the n8n workflow](workflow.json) · [Read the seven results](n8n-results.json)

## A two-minute test for an automation supplier

Ask the team to show which payment owns D3. Reverse the statement. Ask again. Then give the reviewer a reminder to approve while the second invoice is on its way.

| Statement row | What changed when we checked the cardholder | What the reviewer sees after the second check |
|---|---|---|
| T7, first on the statement | D3 belongs to another employee. Prepare a reminder. | D7 has arrived. Withdraw the reminder even though it was approved. |
| T3, same amount and supplier | D3 belongs here. | No reminder. The row order makes no difference. |
| T4 | The only similar file belongs to another company. | The document is still missing. Show the approved preview only. |
| T5 | No file or approval. | Keep the request on hold. |
| T1 and T2 | Two files for one payment, then €24 against €48 on a separate payment. | Leave both for review. |
| T6 | The file belongs to this payment. | Purchasing still has to investigate two missing cartons. |

For a standard bill workflow, try the checks in your ERP first. If the cardholder record, files and approvals live in separate systems, ask an integration team to replay the case above against a test export. A good demonstration shows the supplier record, who approved the request and what can still stop it. Emble Labs built this exercise to make that conversation concrete.

[Compare integration options](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#choose) · [Follow the warehouse discrepancy](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#receipt-check) · [Discuss a test with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## Reproduce the result

With Node.js 22, unpack the download and run `node check.cjs`, then `node test.cjs`. No installation of packages is needed. The first command compares the local result with the saved n8n output and checks the six bill IDs and purchasing reasons. The second reverses the input, changes an approval and adds duplicate and incomplete records.

With n8n, review and import `workflow.json` into a disposable local workspace. Run it manually and open **Recheck reminders**. We ran n8n 2.50.20 with no external network access. In the **Fictional statement** node, replace the line starting with `const late =` with `const late = []` and run again. T7 should now say **preview only**.

## What the records mean

The [Odoo 19 Community lab](https://github.com/emblelabs/odoo-receipt-replay/blob/237e81c502d4788b0d7220d727bf69fc26c04443/invoice/README.md) supplied six [draft bill records](drafts.csv). A draft in the ERP and a copy of an employee’s invoice are separate things. Emble Labs invented the statement, file references, company and employee codes, decisions and amounts for this test. T7 has no ERP draft. The loose rule is a comparison we wrote. This exercise does not measure Odoo’s matching algorithm or a customer deployment.

The stricter rule assumes reliable cardholder IDs and a complete statement. Even an exact match can be wrong if a second purchase has yet to appear. Repeated purchases with identical keys in the same batch require review. We simulate approvals and a late file in one run. The workflow has no mailbox, message delivery, payment, AI model or live ERP connection. A production pilot would also need to demonstrate permissions, document provenance and what happens if a file arrives after the last check.
