# SI JIHAD - Sistem Informasi Jejak Kehadiran dan Administrasi Digital

**Pondok Pesantren Al-Hikmah 2 Brebes**
*"Mengintegrasikan Presensi, Administrasi, dan Monitoring Santri."*

## Teknologi
- **Backend:** Python 3.15, Django 6.1
- **Database:** MySQL / MariaDB (XAMPP)
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js, AOS, FullCalendar
- **Ekspor & QR:** `qrcode`, `ReportLab` (PDF), `OpenPyXL` (Excel), `Pillow`

## Cara Menjalankan Proyek (Lokal / XAMPP)
1. Pastikan MySQL XAMPP berjalan.
2. Pastikan virtual environment aktif dan dependensi terpasang (`pip install -r requirements.txt`).
3. Jalankan migrasi dan seed data:
   ```bash
   python manage.py migrate
   python manage.py seed_demo_data
   ```
4. Jalankan server development:
   ```bash
   python manage.py runserver
   ```
5. Buka browser ke `http://127.0.0.1:8000/`.

## Akun Demo (4 Role)
| Role | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Pengurus | `pengurus` | `pengurus123` |
| Santri | `santri` | `santri123` |
| Orang Tua | `orangtua` | `orangtua123` |
