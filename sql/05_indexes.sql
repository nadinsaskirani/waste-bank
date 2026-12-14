USE waste_bank;
CREATE INDEX idx_deposit_time ON deposit (deposited_at);
CREATE INDEX idx_deposit_customer ON deposit (customer_id, deposited_at);
CREATE INDEX idx_item_cover ON deposit_item (deposit_id, type_id, weight_kg);
CREATE INDEX idx_price_lookup ON price_list (type_id, valid_to);
CREATE INDEX idx_ledger_customer ON balance_ledger (customer_id, ledger_id);