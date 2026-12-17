from flask import Blueprint, g

import db
import validators as val
from auth_utils import login_required, roles_required
from errors import fail, to_decimal
from validators import json_body

bp = Blueprint('prices', __name__)


def get_type(tid):
    row = db.query('SELECT type_id, name FROM waste_type WHERE type_id = %s', (tid,), one=True)
    if row is None:
        fail(404, 'NOT_FOUND', 'Waste type not found', 'type_id')
    return row


def active_price(tid):
    return db.query(
        'SELECT price_id, type_id, price_per_kg, valid_from, valid_to '
        'FROM price_list WHERE type_id = %s AND valid_to IS NULL', (tid,), one=True)


@bp.post('/prices')
@roles_required('admin')
def set_price():
    data = json_body()
    val.only_fields(data, {'type_id', 'price_per_kg'})
    for f in ('type_id', 'price_per_kg'):
        if f not in data:
            fail(400, 'REQUIRED', f'{f} is required', f)
    tid = val.int_id(data['type_id'], 'type_id')
    price = to_decimal(data['price_per_kg'], 'price_per_kg', 10, 2)

    # pra-cek supaya pesan error menyebut field dan sebabnya
    get_type(tid)
    old = active_price(tid)
    if old and old['price_per_kg'] == price:
        fail(409, 'SAME_PRICE', f'The active price is already {price}, nothing to change',
             'price_per_kg')

    # staff_id dari token, bukan dari body
    cur = db.get_db().cursor()
    try:
        cur.callproc('sp_set_price', (tid, g.user_id, price))
    finally:
        cur.close()
    db.commit()
    return active_price(tid), 201


@bp.get('/prices/current')
@login_required
def list_current():
    items = db.query('SELECT type_id, name, price_per_kg, valid_from '
                     'FROM v_current_price ORDER BY type_id')
    return {'total': len(items), 'items': items}


@bp.get('/prices/history/<int:tid>')
@login_required
def history(tid):
    t = get_type(tid)
    items = db.query(
        'SELECT p.price_id, p.price_per_kg, p.valid_from, p.valid_to, s.username AS set_by '
        'FROM price_list p JOIN staff s ON s.staff_id = p.set_by '
        'WHERE p.type_id = %s ORDER BY p.valid_from DESC, p.price_id DESC', (tid,))
    return {'type_id': tid, 'name': t['name'], 'total': len(items), 'items': items}