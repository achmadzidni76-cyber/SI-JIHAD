import uuid
from django.db import models
from django.conf import settings
from apps.master_data.models import Kelas, Kamar, TahunAjaran

class Santri(models.Model):
    STATUS_CHOICES = (
        ('AKTIF', 'Aktif'),
        ('LULUS', 'Lulus'),
        ('MUTASI', 'Mutasi / Pindah'),
        ('NONAKTIF', 'Nonaktif'),
    )
    GENDER_CHOICES = (
        ('L', 'Laki-laki'),
        ('P', 'Perempuan'),
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='santri_profile',
        verbose_name='Akun Pengguna'
    )
    nis = models.CharField(max_length=30, unique=True, verbose_name='Nomor Induk Santri (NIS)')
    nama_lengkap = models.CharField(max_length=150, verbose_name='Nama Lengkap')
    foto = models.ImageField(upload_to='santri/', blank=True, null=True, verbose_name='Pas Foto')
    tempat_lahir = models.CharField(max_length=100, verbose_name='Tempat Lahir')
    tanggal_lahir = models.DateField(verbose_name='Tanggal Lahir')
    jenis_kelamin = models.CharField(max_length=1, choices=GENDER_CHOICES, verbose_name='Jenis Kelamin')
    alamat = models.TextField(verbose_name='Alamat Lengkap Asal')
    nomor_telepon = models.CharField(max_length=20, blank=True, null=True, verbose_name='Nomor Telepon/HP')
    tanggal_masuk = models.DateField(verbose_name='Tanggal Masuk Pesantren')
    
    kelas = models.ForeignKey(Kelas, on_delete=models.SET_NULL, null=True, blank=True, related_name='santri_set', verbose_name='Kelas Saat Ini')
    kamar = models.ForeignKey(Kamar, on_delete=models.SET_NULL, null=True, blank=True, related_name='santri_set', verbose_name='Kamar Asrama Saat Ini')
    tahun_ajaran = models.ForeignKey(TahunAjaran, on_delete=models.SET_NULL, null=True, blank=True, related_name='santri_set', verbose_name='Tahun Masuk / Terdaftar')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AKTIF', verbose_name='Status Santri')
    qr_code_token = models.CharField(max_length=64, unique=True, blank=True, verbose_name='Token QR Santri')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['nama_lengkap']
        verbose_name = 'Data Santri'
        verbose_name_plural = 'Daftar Santri'

    def __str__(self):
        return f"{self.nis} - {self.nama_lengkap} ({self.kelas.nama_kelas if self.kelas else 'Tanpa Kelas'})"

    def save(self, *args, **kwargs):
        if not self.qr_code_token:
            self.qr_code_token = uuid.uuid4().hex
        super().save(*args, **kwargs)


class RiwayatKelas(models.Model):
    santri = models.ForeignKey(Santri, on_delete=models.CASCADE, related_name='riwayat_kelas')
    kelas = models.ForeignKey(Kelas, on_delete=models.CASCADE, related_name='riwayat_santri')
    tahun_ajaran = models.ForeignKey(TahunAjaran, on_delete=models.CASCADE)
    tanggal_mulai = models.DateField(auto_now_add=True)
    tanggal_selesai = models.DateField(null=True, blank=True)
    keterangan = models.CharField(max_length=255, blank=True, default='Penempatan Kelas')

    class Meta:
        ordering = ['-tanggal_mulai']
        verbose_name = 'Riwayat Kelas Santri'
        verbose_name_plural = 'Riwayat Kelas Santri'

    def __str__(self):
        return f"{self.santri.nama_lengkap} -> {self.kelas.nama_kelas} ({self.tahun_ajaran.nama})"


class RiwayatKamar(models.Model):
    santri = models.ForeignKey(Santri, on_delete=models.CASCADE, related_name='riwayat_kamar')
    kamar = models.ForeignKey(Kamar, on_delete=models.CASCADE, related_name='riwayat_santri')
    tanggal_mulai = models.DateField(auto_now_add=True)
    tanggal_selesai = models.DateField(null=True, blank=True)
    keterangan = models.CharField(max_length=255, blank=True, default='Penempatan Kamar')

    class Meta:
        ordering = ['-tanggal_mulai']
        verbose_name = 'Riwayat Kamar Santri'
        verbose_name_plural = 'Riwayat Kamar Santri'

    def __str__(self):
        return f"{self.santri.nama_lengkap} -> {self.kamar.nama_kamar}"
