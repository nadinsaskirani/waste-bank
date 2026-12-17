from flask import Blueprint, g, request

import db
import validators as val
from auth_utils import roles_required
from errors import fail, to_decimal
from validators import json_body

bp = Blueprint('withdrawals', __name__)

NO_EDIT = ('Withdrawals cannot be changed or deleted so the ledger and balance audit stay correct. '
           'Corrections are made with a new transaction.')


def page_params():
    out = []
    for name, default, low, high in (('page', 1, 1, 1000000), ('limit', 20, 1, 100)):
        raw = request.args.get(name)
        if raw is None or raw == '':
            out.append(default)
            continue
        if not raw.isdigit() or not (low <= int(raw) <= high):
            fail(400, 'BAD_VALUE', f'{name} must be a whole number between {low} and {high}', name)
        out.append(int(raw))
    return out[0], out[1]


@bp.post('/withdrawals')
@roles_required('officer')
def create_withdrawal():
    data = json_body()
    val.only_fields(data, {'customer_id', 'amount'})
    for f in ('customer_id', 'amount'):
        if f not in data:
            fail(400, 'REQUIRED', f'{f} is required', f)
    cid = val.int_id(data['customer_id'], 'customer_id')
    amount = to_decimal(data['amount'], 'amount', 12, 2)

    # pra-cek supaya pesan menyebut field dan sebabnya
    if db.query('SELECT 1 FROM customer WHERE customer_id = %s', (cid,), one=True) is None:
        fail(404, 'NOT_FOUND', 'Customer not found', 'customer_id')

    # seluruh transaksi ada di sp_withdraw, staff_id dari token bukan dari body
    conn = db.get_db()
    conn.rollback()   # akhiri transaksi baca dari pra-cek
    cur = conn.cursor()
    try:
        cur.callproc('sp_withdraw', (cid, g.user_id, amount))
    finally:
        cur.close()

    row = db.query(
        'SELECT w.withdrawal_id, w.amount, c.balance AS new_balance '
        'FROM withdrawal w JOIN customer c ON c.customer_id = w.customer_id '
        'WHERE w.customer_id = %s ORDER BY w.withdrawal_id DESC LIMIT 1', (cid,), one=True)
    return row, 201


@bp.get('/withdrawals')
@roles_required('admin', 'officer')
def list_withdrawals():
    page, limit = page_params()
    where, params = '', []
    raw = request.args.get('customer_id')
    if raw is not None and raw != '':
        if not raw.isdigit() or int(raw) < 1:
            fail(400, 'BAD_TYPE', 'customer_id must be a positive integer', 'customer_id')
        where, params = 'WHERE customer_id = %s', [int(raw)]
    total = db.query(f'SELECT COUNT(*) AS n FROM withdrawal {where}', params, one=True)['n']
    items = db.query(
        'SELECT withdrawal_id, customer_id, staff_id, amount, withdrawn_at '
        f'FROM withdrawal {where} ORDER BY withdrawal_id DESC LIMIT %s OFFSET %s',
        params + [limit, (page - 1) * limit])
    return {'page': page, 'limit': limit, 'total': total, 'items': items}


@bp.route('/withdrawals', methods=['PUT', 'DELETE'])
@bp.route('/withdrawals/<int:wid>', methods=['PUT', 'DELETE'])
def not_allowed(wid=None):
    fail(405, 'NOT_ALLOWED', NO_EDIT)