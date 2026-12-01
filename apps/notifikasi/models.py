from django.db import models
from django.conf import settings

class Notifikasi(models.Model):
    KATEGORI_CHOICES = (
        ('KEHADIRAN', 'Presensi & Kehadiran'),
        ('KETERLAMBATAN', 'Keterlambatan'),
        ('IZIN', 'Perizinan'),
        ('SAKIT', 'Laporan Sakit'),
        ('PENGUMUMAN', 'Pengumuman Baru'),
        ('JADWAL', 'Perubahan Jadwal Kegiatan'),
        ('SISTEM', 'Informasi Sistem'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifikasi_set', verbose_name='Penerima')
    judul = models.CharField(max_length=150, verbose_name='Judul Notifikasi')
    pesan = models.TextField(verbose_name='Isi Pesan')
    kategori = models.CharField(max_length=30, choices=KATEGORI_CHOICES, default='SISTEM', verbose_name='Kategori Notifikasi')
    tautan = models.CharField(max_length=255, blank=True, null=True, verbose_name='Tautan Aksi (URL)')
    is_read = models.BooleanField(default=False, verbose_name='Sudah Dibaca')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Waktu Terkirim')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notifikasi'
        verbose_name_plural = 'Daftar Notifikasi'

    def __str__(self):
        read_tag = " [Dibaca]" if self.is_read else " [Baru]"
        return f"{self.user.username} - {self.judul}{read_tag}"
