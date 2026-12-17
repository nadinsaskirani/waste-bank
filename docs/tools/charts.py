"""Charts for Query 1, 2 and 4. Run: python charts.py  (reads waste_bank as root)."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import mysql.connector

sql = (Path(__file__).parents[2] / 'sql' / '03_analysis_queries.sql').read_text(encoding='utf-8')
conn = mysql.connector.connect(host='127.0.0.1', user='root', password='', database='waste_bank')
cur = conn.cursor(dictionary=True)


def run(n):
    block = sql.split(f'-- Query {n}:')[1].split(';')[0]
    cur.execute(block.split('\n', 1)[1])
    return cur.fetchall()


def save(name, title, ylabel):
    plt.title(title)
    plt.ylabel(ylabel)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(Path(__file__).parent / name, dpi=150)
    plt.close()
    print('saved', name)


plt.figure(figsize=(10, 5))
rows = run(1)
months = sorted({r['month'] for r in rows})
for cat in sorted({r['category'] for r in rows}):
    kg = {r['month']: float(r['total_kg']) for r in rows if r['category'] == cat}
    plt.plot(months, [kg.get(m, 0) for m in months], marker='o', label=cat)
    print(cat, {m: round(kg.get(m, 0)) for m in months})
plt.legend()
save('chart_q1_monthly.png', 'Monthly waste per category', 'kg')

for n, key, name, title in ((2, 'waste_type', 'chart_q2_types.png', 'Volume per waste type'),
                            (4, 'drop_point', 'chart_q4_droppoints.png', 'Volume per drop point')):
    rows = run(n)
    plt.figure(figsize=(9, 5))
    plt.bar([r[key] for r in rows], [float(r['total_kg']) for r in rows])
    for r in rows:
        print(r[key], r['total_kg'])
    save(name, title, 'kg')
