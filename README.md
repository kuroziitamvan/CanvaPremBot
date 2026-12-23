# CanvaPremBot

Telegram bot untuk mengelola dan membagikan link undangan Canva yang memang kamu miliki izin untuk distribusikan.

## Fitur
- Owner-only untuk mengubah undangan dan mengelola grup.
- User harus menekan /start di private chat terlebih dahulu.
- Anggota grup terdaftar dapat meminta link dengan /getlink.
- Bot mengirim undangan melalui private chat.
- Link memiliki durasi dan waktu kedaluwarsa yang diatur owner.
- SQLite menyimpan grup, status start user, dan undangan.

## Instalasi VPS
```bash
git clone https://github.com/kuroziitamvan/CanvaPremBot.git
cd CanvaPremBot
bash install.sh
nano .env
./start.sh
```

Isi BOT_TOKEN dari BotFather dan OWNER_ID dengan Telegram numeric user ID milik owner. Jangan unggah file .env ke GitHub.

## Perintah
- /start: aktifkan bot di private chat.
- /getlink: minta undangan dari grup terdaftar.
- /setlink URL | DURASI | DD/MM/YYYY HH:MM: owner mengatur undangan.
- /addgrub: owner mendaftarkan grup, dijalankan di grup.
- /delgrub: owner menghapus grup, dijalankan di grup.
- /groups: owner melihat grup terdaftar.
- /status: owner melihat status undangan.

Pastikan bot menjadi anggota grup. Untuk mengelola grup, owner perlu menjalankan perintah di grup tersebut.
