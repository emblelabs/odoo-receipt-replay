-- Read only from this disposable, one-line-per-order exercise.
-- One row per transfer. The final order total repeats on each row.
WITH inventory AS (
    SELECT q.product_id, sum(q.quantity) AS stock
    FROM stock_quant q JOIN stock_location s ON s.id = q.location_id
    WHERE s.usage = 'internal'
    GROUP BY q.product_id
)
SELECT p.name AS po, l.qty_received, product.default_code, i.stock,
       receipt.name AS receipt, receipt.state, receipt.origin, line.product_uom_qty AS demand,
       line.quantity, line.picked
FROM purchase_order p
JOIN purchase_order_line l ON p.id = l.order_id
JOIN product_product product ON product.id = l.product_id
JOIN stock_move line ON line.purchase_line_id = l.id
JOIN stock_picking receipt ON receipt.id = line.picking_id
JOIN inventory i ON i.product_id = l.product_id
ORDER BY p.id, receipt.id;
