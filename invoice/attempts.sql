SELECT b.ref AS bill, x.attempt, actor.login AS actor, x.permitted,
       EXISTS (SELECT 1 FROM res_groups_users_rel ug JOIN res_groups g ON g.id=ug.gid
               WHERE ug.uid=x.actor AND g.name->>'en_US'='Route receipt discrepancies') AS group_member,
       x.presented, x.current_version, x.outcome, x.tasks
FROM routing_log x
JOIN account_move b ON b.id=x.draft
JOIN res_users actor ON actor.id=x.actor
ORDER BY b.id, x.attempt
