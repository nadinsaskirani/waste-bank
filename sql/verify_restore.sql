USE waste_bank_restore;
SELECT (SELECT COUNT(*) FROM customer) AS customers,
       (SELECT COUNT(*) FROM deposit) AS deposits,
       (SELECT COUNT(*) FROM deposit_item) AS items,
       (SELECT COUNT(*) FROM balance_ledger) AS ledger,
       (SELECT COUNT(*) FROM price_list) AS prices;
SELECT ROUTINE_TYPE, ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA = 'waste_bank_restore';
-- Query 6: must return no rows
SELECT cu.customer_id, cu.balance, COALESCE(SUM(b.amount), 0) AS ledger_total
FROM customer cu LEFT JOIN balance_ledger b ON b.customer_id = cu.customer_id
GROUP BY cu.customer_id, cu.balance
HAVING cu.balance <> ledger_total;
