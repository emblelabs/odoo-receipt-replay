select r.[order] as po,
  case
    when r.action = 'review-count' then 'Held for review'
    when r.receipt = first.receipt then 'Repeated receipt'
    when e.sku != first.sku then 'Wrong item'
    else 'Correct delivery'
  end as outcome,
  r.source, r.rule, r.step, r.receipt, e.sku, r.received
from record r
join events e on r.step = e.step
join events first on cast(first.step as integer) = 1
where (r.action = 'validate' and cast(r.received as real) = 12)
   or r.action = 'review-count'
order by po
