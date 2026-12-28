# Can a delivery be counted twice?

Emble Labs · Supplier demo checklist for Odoo 19 Purchase and Inventory

Ask the supplier to share a test database on screen. Use a confirmed purchase order for **12 cartons of BX-24**. Agree on the receiving location, the unit and who may validate a receipt. Keep other stock activity paused. Record the starting on-hand quantities of BX-24 and one other item.

## Watch the records change

After **each** step, have the operator refresh Inventory before sending the next request. Record the proposed action, any draft or waiting transfer, the completed stock move IDs and quantities, on-hand changes since the start and the outstanding balance. Match each delivery reference to the internal receipt. A message saying “received” is insufficient evidence.

1. **Short delivery.** Present GRN-318 for 10 cartons of BX-24. Complete the authorised receipt, keep two on backorder and withhold the acknowledgement from the sender. Can you find the completed move for ten and the open transfer for two?
2. **Lost acknowledgement.** Once the operator confirms the stock change, resend GRN-318 unchanged. Can the sender recover the original result? Look for a second draft someone could accidentally validate later. The stock increase should still be ten.
3. **Changed quantity.** Reuse GRN-318 with a different quantity. Ask who resolves the conflict and where both versions can be inspected. Check that the first receipt remains intact and stock is still up ten.
4. **Wrong item.** Give a fresh reference for two cartons of the other item against the BX-24 line. Check both stock counts. The order should still need two BX-24 cartons.
5. **Real balance.** Present GRN-319 for two cartons of BX-24. After validation, reconcile the two deliveries against the order. Look for a net increase of twelve, no outstanding cartons and no extra transfer awaiting validation.

If a step fails, preserve its records before resetting. Mark anything the supplier cannot show as unverified.

## When the bill arrives

A quantity match can hide a repeated receipt. [Try the six draft bills](invoice/README.md) and ask the supplier to show which version the reviewer saw. Check routing permission and payment authority separately.
