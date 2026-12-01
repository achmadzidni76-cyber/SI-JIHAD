from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date, time
from apps.accounts.models import User
from apps.master_data.models import TahunAjaran, Kelas, Kamar
from apps.santri.models import Santri
from apps.pengurus.models import Pengurus
from apps.orang_tua.models import OrangTua, SantriOrangTua
from apps.kegiatan.models import KategoriKegiatan, Kegiatan, JadwalKegiatan
from apps.presensi.models import SesiPresensi, Presensi
from apps.pengumuman.models import KategoriPengumuman, Pengumuman
from apps.notifikasi.models import Notifikasi


class Command(BaseCommand):
    help = 'Mengisi data awal dan akun demo untuk SI JIHAD Al-Hikmah 2 Brebes'

    def handle(self, *args, **options):
        self.stdout.write('Memulai seeding data SI JIHAD...')

        # 1. Tahun Ajaran
        ta, _ = TahunAjaran.objects.get_or_create(
            nama='2025/2026',
            defaults={'tanggal_mulai': date(2025, 7, 1), 'tanggal_selesai': date(2026, 6, 30), 'is_active': True}
        )

        # 2. Kelas & Kamar
        kelas1, _ = Kelas.objects.get_or_create(nama_kelas='1 Aliyah A', tahun_ajaran=ta, defaults={'tingkat': 'Aliyah'})
        kelas2, _ = Kelas.objects.get_or_create(nama_kelas='2 Tsanawiyah B', tahun_ajaran=ta, defaults={'tingkat': 'Tsanawiyah'})
        kamar1, _ = Kamar.objects.get_or_create(nama_kamar='Asrama Al-Ghazali 01', gedung='Gedung Putra A', defaults={'kapasitas': 20})
        kamar2, _ = Kamar.objects.get_or_create(nama_kamar='Asrama An-Nawawi 02', gedung='Gedung Putra B', defaults={'kapasitas': 20})

        # 3. Demo Users
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={'first_name': 'Administrator', 'last_name': 'SI JIHAD', 'email': 'admin@alhikmah2.ac.id', 'role': 'ADMIN', 'is_staff': True, 'is_superuser': True}
        )
        admin_user.set_password('admin123')
        admin_user.save()

        pengurus_user, _ = User.objects.get_or_create(
            username='pengurus',
            defaults={'first_name': 'Ustadz', 'last_name': 'Hasanuddin', 'email': 'pengurus@alhikmah2.ac.id', 'role': 'PENGURUS'}
        )
        pengurus_user.set_password('pengurus123')
        pengurus_user.save()
        pengurus_prof, _ = Pengurus.objects.get_or_create(
            user=pengurus_user,
            defaults={'id_pengurus': 'PGS-001', 'nama': 'Ust. Hasanuddin', 'jabatan': 'Koordinator Keamanan & Presensi', 'tipe_pengurus': 'PUSAT', 'nomor_telepon': '081234567890'}
        )

        santri_user, _ = User.objects.get_or_create(
            username='santri',
            defaults={'first_name': 'Muhammad', 'last_name': 'Zayd Al-Faruq', 'email': 'santri@alhikmah2.ac.id', 'role': 'SANTRI'}
        )
        santri_user.set_password('santri123')
        santri_user.save()
        santri_prof, _ = Santri.objects.get_or_create(
            user=santri_user,
            defaults={
                'nis': '2025001',
                'nama_lengkap': 'Muhammad Zayd Al-Faruq',
                'tempat_lahir': 'Brebes',
                'tanggal_lahir': date(2009, 5, 14),
                'jenis_kelamin': 'L',
                'alamat': 'Desa Benda, Kec. Sirampog, Kab. Brebes',
                'nomor_telepon': '085612345678',
                'tanggal_masuk': date(2024, 7, 15),
                'kelas': kelas1,
                'kamar': kamar1,
                'tahun_ajaran': ta,
                'status': 'AKTIF',
            }
        )

        # Tambah santri kedua untuk kelengkapan data
        santri2_user, _ = User.objects.get_or_create(
            username='2025002',
            defaults={'first_name': 'Ahmad', 'last_name': 'Rifqi Maulana', 'role': 'SANTRI'}
        )
        santri2_user.set_password('santri123')
        santri2_user.save()
        santri2_prof, _ = Santri.objects.get_or_create(
            user=santri2_user,
            defaults={
                'nis': '2025002',
                'nama_lengkap': 'Ahmad Rifqi Maulana',
                'tempat_lahir': 'Tegal',
                'tanggal_lahir': date(2010, 2, 20),
                'jenis_kelamin': 'L',
                'alamat': 'Slawi, Kab. Tegal',
                'tanggal_masuk': date(2024, 7, 15),
                'kelas': kelas2,
                'kamar': kamar2,
                'tahun_ajaran': ta,
                'status': 'AKTIF',
            }
        )

        ot_user, _ = User.objects.get_or_create(
            username='orangtua',
            defaults={'first_name': 'Bapak H. Abdullah', 'last_name': 'Mubarok', 'email': 'orangtua@gmail.com', 'role': 'ORANG_TUA'}
        )
        ot_user.set_password('orangtua123')
        ot_user.save()
        ot_prof, _ = OrangTua.objects.get_or_create(
            user=ot_user,
            defaults={
                'id_orang_tua': 'OT-001',
                'nama': 'H. Abdullah Mubarok',
                'nomor_telepon': '081398765432',
                'email': 'orangtua@gmail.com',
                'alamat': 'Desa Benda, Kec. Sirampog, Brebes',
                'pekerjaan': 'Wiraswasta',
                'is_verified': True,
            }
        )
        SantriOrangTua.objects.get_or_create(orang_tua=ot_prof, santri=santri_prof, defaults={'hubungan': 'AYAH', 'is_primary': True})

        # 4. Kategori Kegiatan, Kegiatan & Jadwal
        kat_ibadah, _ = KategoriKegiatan.objects.get_or_create(nama='Ibadah Wajib', defaults={'warna_label': '#176B45'})
        kat_ngaji, _ = KategoriKegiatan.objects.get_or_create(nama='Pengajian Kitab', defaults={'warna_label': '#D6AE55'})
        kat_diniyah, _ = KategoriKegiatan.objects.get_or_create(nama='Madrasah Diniyah', defaults={'warna_label': '#123B2A'})

        keg1, _ = Kegiatan.objects.get_or_create(nama='Sholat Subuh Berjamaah', defaults={'kategori': kat_ibadah, 'deskripsi': 'Sholat Subuh berjamaah di Masjid Jami Al-Hikmah 2', 'target_peserta': 'SEMUA'})
        keg2, _ = Kegiatan.objects.get_or_create(nama='Ngaji Bandongan Ba\'da Maghrib', defaults={'kategori': kat_ngaji, 'deskripsi': 'Kajian kitab kuning bersama pengasuh', 'target_peserta': 'SEMUA'})
        keg3, _ = Kegiatan.objects.get_or_create(nama='Madrasah Diniyah Sore', defaults={'kategori': kat_diniyah, 'deskripsi': 'Pembelajaran diniyah sesuai kelas masing-masing', 'target_peserta': 'SEMUA'})

        jadwal1, _ = JadwalKegiatan.objects.get_or_create(
            kegiatan=keg1, tipe_pengulangan='HARIAN',
            defaults={'jam_mulai': time(4, 30), 'jam_selesai': time(5, 15), 'jam_buka_presensi': time(4, 15), 'batas_tepat_waktu': time(4, 40), 'jam_tutup_presensi': time(5, 15)}
        )
        JadwalKegiatan.objects.get_or_create(
            kegiatan=keg2, tipe_pengulangan='HARIAN',
            defaults={'jam_mulai': time(18, 15), 'jam_selesai': time(19, 15), 'jam_buka_presensi': time(18, 0), 'batas_tepat_waktu': time(18, 25), 'jam_tutup_presensi': time(19, 15)}
        )

        # 5. Sesi Presensi Hari Ini (1 aktif) + riwayat
        now = timezone.now()
        today = timezone.localdate()
        sesi_today, created_sesi = SesiPresensi.objects.get_or_create(
            kegiatan=keg1, tanggal=today,
            defaults={
                'jadwal': jadwal1,
                'jam_buka': now - timezone.timedelta(minutes=5),
                'batas_tepat_waktu': now + timezone.timedelta(minutes=25),
                'jam_tutup': now + timezone.timedelta(minutes=60),
                'status': 'DIBUKA',
                'created_by': admin_user,
            }
        )
        if created_sesi:
            Presensi.objects.get_or_create(sesi=sesi_today, santri=santri_prof, defaults={'status': 'BELUM_PRESENSI', 'metode': 'SISTEM'})
            Presensi.objects.get_or_create(sesi=sesi_today, santri=santri2_prof, defaults={'status': 'HADIR', 'waktu_presensi': now, 'metode': 'QR_SCAN'})

        # 6. Pengumuman Publik & Internal
        kat_pub, _ = KategoriPengumuman.objects.get_or_create(nama='Informasi Resmi')
        kat_agenda, _ = KategoriPengumuman.objects.get_or_create(nama='Agenda Pesantren')

        Pengumuman.objects.get_or_create(
            judul='Penerimaan Santri Baru Pondok Pesantren Al-Hikmah 2 Brebes Tahun Ajaran 2025/2026',
            defaults={
                'kategori': kat_pub,
                'ringkasan': 'Informasi resmi jadwal pendaftaran, persyaratan, dan alur seleksi santri baru.',
                'isi': 'Pondok Pesantren Al-Hikmah 2 Brebes membuka pendaftaran santri baru jenjang SMP, MTs, SMA, MA, dan SMK. Seluruh presensi dan administrasi santri kini terintegrasi melalui sistem SI JIHAD.',
                'tipe_visibilitas': 'PUBLIK',
                'status': 'DIPUBLIKASIKAN',
                'is_penting': True,
                'penulis': admin_user,
            }
        )
        Pengumuman.objects.get_or_create(
            judul='Sosialisasi Penggunaan Presensi QR Digital SI JIHAD',
            defaults={
                'kategori': kat_agenda,
                'ringkasan': 'Seluruh santri wajib melakukan presensi digital pada setiap kegiatan wajib pesantren.',
                'isi': 'Diberitahukan kepada seluruh santri dan pengurus agar senantiasa membawa atau mengakses akun SI JIHAD saat pelaksanaan kegiatan wajib untuk pencatatan kehadiran secara real-time.',
                'tipe_visibilitas': 'INTERNAL',
                'target_role': 'SEMUA',
                'status': 'DIPUBLIKASIKAN',
                'penulis': admin_user,
            }
        )

        # 7. Notifikasi awal
        Notifikasi.objects.get_or_create(
            user=ot_user,
            judul='Selamat Datang di Portal Wali Santri SI JIHAD',
            defaults={'pesan': 'Anda kini dapat memantau kehadiran putra/putri Anda secara real-time.', 'kategori': 'SISTEM', 'tautan': '/orang-tua/monitoring/'}
        )

        self.stdout.write(self.style.SUCCESS('Data demo SI JIHAD berhasil dibuat!'))
