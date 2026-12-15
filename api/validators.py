import re
from datetime import datetime
from flask import request
from errors import fail


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        fail(400, 'BAD_JSON', 'Body must be valid JSON')
    return data


def only_fields(data, allowed):
    for k in data:
        if k not in allowed:
            if k == 'balance':
                fail(400, 'FIELD_NOT_ALLOWED',
                     'Field balance cannot be changed directly; the balance only changes through deposits and withdrawals', k)
            fail(400, 'FIELD_NOT_ALLOWED', f'Field {k} is unknown or cannot be changed', k)


def int_id(v, field):
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        fail(400, 'BAD_TYPE', f'{field} must be a positive integer', field)
    return v


def text(v, field, max_len, required=True):
    if v is None or (isinstance(v, str) and not v.strip()):
        if required:
            fail(400, 'REQUIRED', f'{field} is required', field)
        return None
    if not isinstance(v, str):
        fail(400, 'BAD_TYPE', f'{field} must be text', field)
    v = v.strip()
    if len(v) > max_len:
        fail(400, 'TOO_LONG', f'{field} is at most {max_len} characters', field)
    return v


def phone(v):
    v = text(v, 'phone', 20)
    if not re.fullmatch(r'\d{8,15}', v):
        fail(400, 'BAD_TYPE', 'phone must be 8-15 digits', 'phone')
    return v


def username(v):
    v = text(v, 'username', 40)
    if not re.fullmatch(r'[A-Za-z0-9_]{3,40}', v):
        fail(400, 'BAD_VALUE', 'username must be 3-40 characters: letters, digits, _', 'username')
    return v


def password(v):
    if not isinstance(v, str) or len(v) < 8 or len(v.encode('utf-8')) > 72:
        fail(400, 'BAD_VALUE', 'password must be 8-72 characters', 'password')
    return v


def one_of(v, field, options):
    if v not in options:
        fail(400, 'BAD_VALUE', f'{field} must be {", ".join(options)}', field)
    return v


def date_str(v, field):
    if not isinstance(v, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', v):
        fail(400, 'BAD_DATE', f'{field} is not a valid date (YYYY-MM-DD)', field)
    try:
        return datetime.strptime(v, '%Y-%m-%d').date()
    except ValueError:
        fail(400, 'BAD_DATE', f'{field} is not a valid date (YYYY-MM-DD)', field)