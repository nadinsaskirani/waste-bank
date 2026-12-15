# MongoDB Replica Set

## Konfigurasi
- 3 node di satu komputer: port 27017, 27018, 27019
- Nama replica set: rs0
- Connection string: mongodb://localhost:27017,localhost:27018,localhost:27019/waste_bank?replicaSet=rs0
- Database: waste_bank, koleksi: deposit_logs (500 log, deposit_id 1-500)

## Sebelum failover
- localhost:27017 PRIMARY
- localhost:27018 SECONDARY
- localhost:27019 SECONDARY
- Jumlah log: 500

## Primary (27017) dimatikan dengan Ctrl+C
- Script menulis data ke koleksi sementara terus-menerus selama primary dimatikan
- Jeda penulisan terpanjang: 0,25 detik, jadi tidak ada gangguan penulisan yang terasa
- Status sesudah primary dimatikan:
- localhost:27017 (not reachable/healthy)
- localhost:27018 PRIMARY (primary baru, terpilih otomatis)
- localhost:27019 SECONDARY

## Setelah node 27017 dinyalakan lagi
- localhost:27017 SECONDARY (bergabung kembali, tidak merebut primary kembali)
- localhost:27018 PRIMARY
- localhost:27019 SECONDARY

## Catatan
- Ctrl+C adalah shutdown halus: primary menyerahkan jabatan lebih dulu, sehingga perpindahan sangat cepat. Pada crash mendadak, pemilihan primary baru biasanya lebih lama (belasan detik).
- Primary tidak selalu tetap di node yang sama, node mana pun bisa terpilih pada pemilihan berikutnya.

## Kesimpulan
Saat primary mati, node lain otomatis menjadi primary baru dan penulisan hampir tidak terputus, sehingga layanan log tidak terhenti. Node yang dinyalakan kembali bergabung sebagai SECONDARY.