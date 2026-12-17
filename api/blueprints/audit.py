"""Balance audit (P4): Query 6."""
from flask import Blueprint

import db
from auth_utils import roles_required

bp = Blueprint('audit', __name__)

MISMATCH = """
SELECT cu.customer_id, cu.full_name, cu.balance,
       COALESCE(SUM(b.amount), 0) AS ledger_total
FROM customer cu
LEFT JOIN balance_ledger b ON b.customer_id = cu.customer_id
GROUP BY cu.customer_id, cu.full_name, cu.balance
HAVING cu.balance <> ledger_total"""


@bp.get('/audit/balance-mismatch')
@roles_required('admin')
def balance_mismatch():
    rows = db.query(MISMATCH)
    return {'count': len(rows), 'rows': rows}
