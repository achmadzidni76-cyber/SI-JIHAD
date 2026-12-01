from django.db import models
from apps.master_data.models import Kelas, Kamar

class KategoriKegiatan(models.Model):
    nama = models.CharField(max_length=100, unique=True, verbose_name='Nama Kategori')
    deskripsi = models.TextField(blank=True, verbose_name='Deskripsi')
    warna_label = models.CharField(max_length=20, default='#176B45', verbose_name='Warna Label Hex')

    class Meta:
        verbose_name = 'Kategori Kegiatan'
        verbose_name_plural = 'Daftar Kategori Kegiatan'

    def __str__(self):
        return self.nama


class Kegiatan(models.Model):
    TARGET_CHOICES = (
        ('SEMUA', 'Semua Santri'),
        ('KELAS_TERTENTU', 'Berdasarkan Kelas Tertentu'),
        ('KAMAR_TERTENTU', 'Berdasarkan Kamar / Asrama Tertentu'),
    )

    nama = models.CharField(max_length=150, verbose_name='Nama Kegiatan') # Contoh: Salat Subuh Berjamaah
    kategori = models.ForeignKey(KategoriKegiatan, on_delete=models.PROTECT, related_name='daftar_kegiatan', verbose_name='Kategori Kegiatan')
    deskripsi = models.TextField(blank=True, verbose_name='Deskripsi Kegiatan')
    target_peserta = models.CharField(max_length=30, choices=TARGET_CHOICES, default='SEMUA', verbose_name='Target Peserta')
    
    kelas_wajib = models.ManyToManyField(Kelas, blank=True, related_name='kegiatan_diwajibkan', verbose_name='Kelas yang Diwajibkan')
    kamar_wajib = models.ManyToManyField(Kamar, blank=True, related_name='kegiatan_diwajibkan', verbose_name='Kamar yang Diwajibkan')
    
    status = models.BooleanField(default=True, verbose_name='Status Aktif')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['nama']
        verbose_name = 'Kegiatan Pesantren'
        verbose_name_plural = 'Daftar Kegiatan Pesantren'

    def __str__(self):
        return f"{self.nama} ({self.kategori.nama})"


class JadwalKegiatan(models.Model):
    PENGULANGAN_CHOICES = (
        ('HARIAN', 'Setiap Hari'),
        ('MINGGUAN', 'Setiap Pekan (Hari Tertentu)'),
        ('BULANAN', 'Bulanan'),
        ('SEKALI', 'Satu Kali Pelaksanaan'),
    )

    HARI_CHOICES = (
        (0, 'Senin'),
        (1, 'Selasa'),
        (2, 'Rabu'),
        (3, 'Kamis'),
        (4, 'Jumat'),
        (5, 'Sabtu'),
        (6, 'Ahad'),
    )

    kegiatan = models.ForeignKey(Kegiatan, on_delete=models.CASCADE, related_name='daftar_jadwal', verbose_name='Kegiatan')
    tipe_pengulangan = models.CharField(max_length=20, choices=PENGULANGAN_CHOICES, default='HARIAN', verbose_name='Tipe Pengulangan')
    hari = models.IntegerField(choices=HARI_CHOICES, null=True, blank=True, verbose_name='Hari (Khusus Mingguan)')
    tanggal_spesifik = models.DateField(null=True, blank=True, verbose_name='Tanggal Khusus (Khusus Satu Kali)')
    
    jam_mulai = models.TimeField(verbose_name='Jam Mulai Kegiatan')
    jam_selesai = models.TimeField(verbose_name='Jam Selesai Kegiatan')
    jam_buka_presensi = models.TimeField(verbose_name='Jam Buka Presensi')
    batas_tepat_waktu = models.TimeField(verbose_name='Batas Tepat Waktu (Sebelum Terlambat)')
    jam_tutup_presensi = models.TimeField(verbose_name='Jam Tutup Presensi')
    
    is_active = models.BooleanField(default=True, verbose_name='Status Jadwal Aktif')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['jam_mulai']
        verbose_name = 'Jadwal Kegiatan'
        verbose_name_plural = 'Daftar Jadwal Kegiatan'

    def __str__(self):
        if self.tipe_pengulangan == 'HARIAN':
            waktu_str = "Setiap Hari"
        elif self.tipe_pengulangan == 'MINGGUAN':
            waktu_str = f"Setiap {self.get_hari_display()}"
        else:
            waktu_str = f"Tgl {self.tanggal_spesifik}"
        return f"{self.kegiatan.nama} - {waktu_str} ({self.jam_mulai.strftime('%H:%M')} - {self.jam_selesai.strftime('%H:%M')})"


class JadwalPengecualian(models.Model):
    jadwal = models.ForeignKey(JadwalKegiatan, on_delete=models.CASCADE, related_name='pengecualian_set', verbose_name='Jadwal Acuan')
    tanggal = models.DateField(verbose_name='Tanggal Pengecualian / Libur')
    alasan = models.TextField(verbose_name='Alasan Pengecualian (Misal: Libur Nasional / Acara Akbar)')
    is_cancelled = models.BooleanField(default=True, verbose_name='Dibatalkan')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('jadwal', 'tanggal')
        verbose_name = 'Pengecualian Jadwal'
        verbose_name_plural = 'Daftar Pengecualian Jadwal'

    def __str__(self):
        return f"{self.jadwal.kegiatan.nama} - Libur {self.tanggal} ({self.alasan})"
