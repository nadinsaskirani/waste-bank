from flask import Blueprint

import db
import validators as val
from auth_utils import login_required, roles_required
from errors import fail
from validators import json_body

bp = Blueprint('drop_points', __name__)

COLS = 'drop_point_id, name, address'


def get_drop_point(did):
    row = db.query(f'SELECT {COLS} FROM drop_point WHERE drop_point_id = %s', (did,), one=True)
    if row is None:
        fail(404, 'NOT_FOUND', 'Drop point not found')
    return row


@bp.post('/drop-points')
@roles_required('admin')
def create_drop_point():
    data = json_body()
    val.only_fields(data, {'name', 'address'})
    name = val.text(data.get('name'), 'name', 80)
    address = val.text(data.get('address'), 'address', 200)

    new_id, _ = db.execute(
        'INSERT INTO drop_point (name, address) VALUES (%s, %s)',
        (name, address))
    db.commit()
    return get_drop_point(new_id), 201


@bp.get('/drop-points')
@login_required
def list_drop_points():
    items = db.query(f'SELECT {COLS} FROM drop_point ORDER BY drop_point_id')
    return {'total': len(items), 'items': items}


@bp.get('/drop-points/<int:did>')
@login_required
def get_one(did):
    return get_drop_point(did)


@bp.put('/drop-points/<int:did>')
@roles_required('admin')
def update_drop_point(did):
    data = json_body()
    val.only_fields(data, {'name', 'address'})
    if not data:
        fail(400, 'REQUIRED', 'Send at least one of name, address')
    get_drop_point(did)

    sets, params = [], []
    if 'name' in data:
        sets.append('name = %s')
        params.append(val.text(data['name'], 'name', 80))
    if 'address' in data:
        sets.append('address = %s')
        params.append(val.text(data['address'], 'address', 200))

    params.append(did)
    db.execute('UPDATE drop_point SET ' + ', '.join(sets) + ' WHERE drop_point_id = %s', params)
    db.commit()
    return get_drop_point(did)


@bp.delete('/drop-points/<int:did>')
@roles_required('admin')
def delete_drop_point(did):
    get_drop_point(did)
    n = db.query('SELECT COUNT(*) AS n FROM deposit WHERE drop_point_id = %s',
                 (did,), one=True)['n']
    if n:
        word = 'deposit' if n == 1 else 'deposits'
        fail(409, 'IN_USE', f'Drop point is used by {n} {word} and cannot be deleted.')
    # if a deposit sneaks in between the count and the delete, MySQL error 1451
    # is translated to 409 IN_USE by errors.py
    db.execute('DELETE FROM drop_point WHERE drop_point_id = %s', (did,))
    db.commit()
    return {'deleted': did}
