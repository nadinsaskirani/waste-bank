# Recovery runbook (P4)

Backup file: `backup\waste_bank_20261214_1648.sql` (from Nina). Practice database: `waste_bank_restore`.

1. Note the start time.
2. Restore:
   `mysql -u root -e "CREATE DATABASE waste_bank_restore CHARACTER SET utf8mb4"`
   `mysql -u root waste_bank_restore < backup\waste_bank_20261214_1648.sql`
3. Simulate the disaster: `mysql -u root -e "DROP DATABASE waste_bank_restore"`, then repeat step 2.
4. Verify with `sql\verify_restore.sql`.
5. Note the end time.

| Check | Expected | Result |
|---|---|---|
| customer / deposit / deposit_item | 100 / 3000 / 11601 | 100 / 3000 / 11601 |
| balance_ledger / price_list | 2966 / 13 | 2966 / 13 |	
| Procedures and function | sp_set_price, sp_withdraw, fn_balance_from_ledger | all 3 present |
| Query 6 | no rows | no rows |
| Recovery time | measured | first run about 22 seconds, second run about 13 seconds |