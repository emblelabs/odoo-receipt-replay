SELECT b.policy,o.name AS po,b.requested,b.needed,b.demand,b.latest,b.applied,
 l.id AS line,l.product_qty::int AS units,l.date_planned::date AS promised,
 l.qty_received::int AS received,m.id AS move,m.product_uom_qty::int AS move_units,
 m.date_deadline::date AS deadline, m.state AS move_state,
 (SELECT count(*) FROM mail_activity WHERE res_model='purchase.order'
     AND res_id=o.id AND summary='Review supplier dates') AS review_tasks
FROM build_plan b JOIN purchase_order o ON o.id=b.po
JOIN purchase_order_line l ON l.order_id=o.id
LEFT JOIN stock_move m ON m.purchase_line_id=l.id
ORDER BY b.policy,l.id,m.id;
