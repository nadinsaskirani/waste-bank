import os
import sys
from pathlib import Path

import bcrypt
import mysql.connector
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / '.env')

# Safety: never touch the clean waste_bank database
if os.getenv('DB_NAME') != 'waste_bank_demo':
    sys.exit(f"Refusing to run: DB_NAME is {os.getenv('DB_NAME')!r}, expected 'waste_bank_demo'")


def need(name):
    v = os.getenv(name)
    if not v or len(v) < 8 or len(v.encode('utf-8')) > 72:
        sys.exit(f'{name} must be set in .env (8-72 characters)')
    return v


def hash_pw(pw):
    h = bcrypt.hashpw(pw.encode('utf-8'), bcrypt.gensalt(rounds=10)).decode('utf-8')
    if len(h) != 60:
        sys.exit('Unexpected bcrypt hash length')
    return h


admin_hash = hash_pw(need('ADMIN_PASSWORD'))
officer_hash = hash_pw(need('OFFICER_PASSWORD'))
customer_hash = hash_pw(need('CUSTOMER_PASSWORD'))

targets = [('staff', 'admin1', admin_hash),
           ('staff', 'officer1', officer_hash),
           ('staff', 'officer2', officer_hash)]
targets += [('customer', f'user{i}', customer_hash) for i in range(1, 11)]

conn = mysql.connector.connect(
    host=os.getenv('DB_HOST', '127.0.0.1'),
    port=int(os.getenv('DB_PORT', '3306')),
    user=os.getenv('DB_USER'),
    password=os.getenv('DB_PASSWORD'),
    database=os.getenv('DB_NAME'),
    charset='utf8mb4',
)
cur = conn.cursor()
updated, missing = 0, []
for table, uname, h in targets:
    cur.execute(f'UPDATE {table} SET password_hash = %s WHERE username = %s', (h, uname))
    if cur.rowcount == 1:
        updated += 1
    else:
        missing.append(f'{table}:{uname}')
conn.commit()
cur.close()
conn.close()

print(f'Updated {updated} of {len(targets)} accounts')
if missing:
    print('Not found:', ', '.join(missing))