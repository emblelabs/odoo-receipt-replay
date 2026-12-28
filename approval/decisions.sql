-- Independently inspect the connector journal in the disposable lab.
SELECT a.po, a.approval, reviewed->>'transfer' AS checked_transfer,
       reviewed->>'ref' AS checked_ref, reviewed->>'units' AS checked_units,
       reviewed->>'revision' AS checked_version, compared->>'transfer' AS active_transfer,
       compared->>'ref' AS active_ref, compared->>'units' AS active_units,
       compared->>'revision' AS active_version, a.outcome
  FROM lab_approval a
 ORDER BY a.po, a.approval;
