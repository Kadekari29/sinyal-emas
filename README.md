# Bot Sinyal XAUUSD H1 → Telegram

Bot ini mengecek emas **setiap jam** di server GitHub (gratis) dan mengirim pesan Telegram
saat muncul sinyal **▲ BUY** atau **▼ SELL**. Logikanya sama dengan indikator Confluence Trend:
SuperTrend (10, 3,5) + EMA 200 + RSI 14 + filter tren D1. Komputer kamu tidak perlu menyala.

Isi folder:
- `signal_bot.py`: program bot
- `requirements.txt`: daftar library Python
- `state.json`: catatan sinyal terakhir, supaya pesan tidak terkirim dua kali
- `.github/workflows/signal.yml`: jadwal otomatis setiap jam

---

## Langkah 1: Buat bot Telegram (± 3 menit)

1. Di Telegram, cari **@BotFather** (pastikan ada centang biru), lalu kirim `/newbot`.
2. Masukkan nama bot, lalu username yang berakhiran `bot` (contoh: `sinyal_emasku_bot`).
3. BotFather mengirim **token**, bentuknya seperti `123456789:AAH...`.
   **Rahasiakan token ini**, karena siapa pun yang memegangnya bisa mengendalikan bot kamu.
4. Buka bot baru kamu di Telegram, tekan **Start**, lalu kirim pesan apa saja, misalnya `halo`.
5. Di browser, buka alamat ini (ganti `<TOKEN>` dengan token kamu):
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
   Cari tulisan `"chat":{"id":` lalu salin angka sesudahnya. Itu **chat ID** kamu (contoh: `987654321`).

## Langkah 2: Buat repository GitHub (± 5 menit)

1. Daftar atau login di **github.com**.
2. Klik **+** (kanan atas), pilih **New repository**, beri nama misalnya `sinyal-emas`, pilih **Private**,
   lalu klik **Create repository**.
3. Klik **uploading an existing file**, lalu upload `signal_bot.py`, `requirements.txt`,
   `state.json`, dan `README.md`. Klik **Commit changes**.
4. File workflow ada di folder tersembunyi, jadi buat lewat menu: klik **Add file**, pilih **Create new file**,
   ketik nama `.github/workflows/signal.yml`, tempel isi file `signal.yml`, lalu klik **Commit changes**.

## Langkah 3: Simpan token dan chat ID sebagai rahasia

Di repository: **Settings** → **Secrets and variables** → **Actions** → **New repository secret**

| Name | Secret |
|---|---|
| `TELEGRAM_TOKEN` | token dari BotFather |
| `TELEGRAM_CHAT_ID` | angka chat ID |

Opsional: kalau hanya mau sinyal BUY, buka tab **Variables**, klik **New repository variable**,
lalu isi Name `BUY_ONLY` dan Value `1`.

## Langkah 4: Tes

1. Buka tab **Actions**. Kalau diminta, klik tombol hijau untuk mengaktifkan workflow.
2. Pilih **XAUUSD signal** di kiri, klik **Run workflow**, centang **Kirim pesan tes ke Telegram**,
   lalu klik **Run workflow**.
3. Dalam 1–2 menit, Telegram kamu menerima pesan "✅ Bot Confluence Trend terhubung".

Selesai. Mulai sekarang bot berjalan sendiri setiap jam (menit ke-5).

---

## Kalau ada masalah

- **Tidak ada pesan tes**: buka tab Actions, klik run yang gagal, lalu lihat langkah yang merah.
  Biasanya penyebabnya token atau chat ID salah ketik, atau kamu belum menekan Start di bot.
- **Langkah "Simpan state" gagal (permission denied)**: buka Settings → Actions → General →
  Workflow permissions, pilih **Read and write permissions**, lalu klik Save.
- **Kuota gratis**: repository Private mendapat sekitar 2.000 menit Actions per bulan. Bot ini memakai
  sekitar 1 menit per jalan, jadi sekitar 720 menit per bulan.

## Batasan yang perlu diketahui

- Harga berasal dari **emas futures di Yahoo Finance (GC=F)**, bukan Exness. Selisihnya biasanya
  beberapa dolar, jadi sinyalnya mirip tapi tidak selalu sama persis. **Cek chart Exness sebelum entry.**
- Jadwal GitHub kadang terlambat 5–20 menit. Bot mengecek ulang 4 jam terakhir, jadi sinyal
  tetap terkirim walaupun sedikit terlambat.
- Bot hanya **memberi tahu**, tidak membuka posisi. Keputusan entry tetap di tangan kamu.
