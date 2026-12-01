from django.db import models
from django.conf import settings
from apps.santri.models import Santri

class Perizinan(models.Model):
    JENIS_CHOICES = (
        ('IZIN', 'Izin Keperluan Mendesak/Keluarga'),
        ('SAKIT', 'Izin Sakit / Perawatan'),
        ('PULANG', 'Izin Pulang ke Rumah (Sambangan)'),
    )

    STATUS_CHOICES = (
        ('MENUNGGU', 'Menunggu Verifikasi'),
        ('DISETUJUI', 'Disetujui Pengurus/Admin'),
        ('DITOLAK', 'Ditolak'),
    )

    santri = models.ForeignKey(Santri, on_delete=models.CASCADE, related_name='daftar_izin', verbose_name='Santri')
    diajukan_oleh = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='pengajuan_izin_set', verbose_name='Diajukan Oleh')
    jenis_izin = models.CharField(max_length=20, choices=JENIS_CHOICES, default='IZIN', verbose_name='Jenis Perizinan')
    tanggal_mulai = models.DateField(verbose_name='Tanggal Mulai Izin')
    tanggal_selesai = models.DateField(verbose_name='Tanggal Selesai Izin')
    alasan = models.TextField(verbose_name='Alasan Lengkap Pengajuan')
    dokumen_pendukung = models.FileField(upload_to='perizinan/', blank=True, null=True, verbose_name='Surat Dokter / Dokumen Bukti')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='MENUNGGU', verbose_name='Status Verifikasi')
    catatan_petugas = models.TextField(blank=True, verbose_name='Catatan Petugas Verifikator')
    diverifikasi_oleh = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='izin_diverifikasi_set', verbose_name='Diverifikasi Oleh')
    diverifikasi_pada = models.DateTimeField(null=True, blank=True, verbose_name='Waktu Verifikasi')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Data Perizinan'
        verbose_name_plural = 'Daftar Perizinan & Sakit'

    def __str__(self):
        return f"{self.santri.nama_lengkap} - {self.get_jenis_izin_display()} ({self.tanggal_mulai} s.d {self.tanggal_selesai}) [{self.get_status_display()}]"
