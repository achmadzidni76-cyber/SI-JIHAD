from django.db import models
from django.conf import settings
from apps.master_data.models import Kamar, Kelas

class Pengurus(models.Model):
    TIPE_CHOICES = (
        ('PUSAT', 'Pengurus Pusat Pesantren'),
        ('KAMAR', 'Pengurus Kamar / Asrama'),
        ('KELAS', 'Pengurus Kelas / Diniyah'),
        ('KEGIATAN', 'Pengurus Divisi Kegiatan / Ibadah'),
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='pengurus_profile',
        verbose_name='Akun Pengguna'
    )
    id_pengurus = models.CharField(max_length=30, unique=True, verbose_name='ID / NIP Pengurus')
    nama = models.CharField(max_length=150, verbose_name='Nama Lengkap Pengurus')
    foto = models.ImageField(upload_to='pengurus/', blank=True, null=True, verbose_name='Foto Profil')
    jabatan = models.CharField(max_length=100, verbose_name='Amanah / Jabatan') # misal: Sie Keamanan, Wali Asrama
    tipe_pengurus = models.CharField(max_length=20, choices=TIPE_CHOICES, default='PUSAT', verbose_name='Cakupan Tugas')
    
    kamar_binaan = models.ManyToManyField(Kamar, blank=True, related_name='pengurus_binaan', verbose_name='Kamar Tanggung Jawab')
    kelas_binaan = models.ManyToManyField(Kelas, blank=True, related_name='pengurus_binaan', verbose_name='Kelas Tanggung Jawab')
    
    nomor_telepon = models.CharField(max_length=20, blank=True, null=True, verbose_name='Nomor WhatsApp/HP')
    status = models.BooleanField(default=True, verbose_name='Status Aktif')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['nama']
        verbose_name = 'Data Pengurus'
        verbose_name_plural = 'Daftar Pengurus'

    def __str__(self):
        return f"{self.id_pengurus} - {self.nama} ({self.jabatan})"
