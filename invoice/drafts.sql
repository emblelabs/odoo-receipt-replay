SELECT po.name AS po, b.ref AS bill, b.state, item.default_code AS sku,
       pl.product_qty AS ordered, pl.qty_received AS received, bl.quantity AS billed,
       (po.partner_id=b.partner_id AND pl.product_id=bl.product_id
        AND pl.product_uom_id=bl.product_uom_id) AS same_line_details,
       t.id AS task, u.login AS owner, t.summary AS reason,
       substring(t.note from '[a-f0-9]{64}') AS task_version
FROM account_move b
JOIN account_move_line bl ON bl.move_id=b.id AND bl.display_type='product'
JOIN purchase_order_line pl ON pl.id=bl.purchase_line_id
JOIN purchase_order po ON po.id=pl.order_id
JOIN product_product item ON item.id=bl.product_id
LEFT JOIN mail_activity t ON t.res_model='account.move' AND t.res_id=b.id
LEFT JOIN res_users u ON u.id=t.user_id
WHERE b.move_type='in_invoice'
ORDER BY po.id
