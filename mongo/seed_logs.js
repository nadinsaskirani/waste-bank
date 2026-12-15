const fs = require('fs');
const ids = fs.readFileSync('ids.txt', 'utf8').split(/\r?\n/).filter(x => x).map(Number);
const levels = ['low', 'medium', 'high'];
const notes = ['Clean and well sorted', 'Some food residue found', 'Needs to be sorted again'];
const pick = arr => arr[Math.floor(Math.random() * arr.length)];
const docs = ids.map(id => ({
deposit_id: id,
contamination_level: pick(levels),
officer_notes: pick(notes),
photos: ['photo_' + id + '_1.jpg'],
created_at: new Date(Date.now() - Math.floor(Math.random() * 60 * 86400000)).toISOString().slice(0, 19)
}));
db.deposit_logs.insertMany(docs);
print('Inserted: ' + docs.length);