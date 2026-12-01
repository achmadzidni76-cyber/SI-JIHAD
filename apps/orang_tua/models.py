from django.db import models
from django.conf import settings
from apps.santri.models import Santri

class OrangTua(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='orang_tua_profile',
        verbose_name='Akun Pengguna'
    )
    id_orang_tua = models.CharField(max_length=30, unique=True, verbose_name='ID Orang Tua')
    nama = models.CharField(max_length=150, verbose_name='Nama Lengkap Orang Tua / Wali')
    nomor_telepon = models.CharField(max_length=20, verbose_name='Nomor WhatsApp Aktif')
    email = models.EmailField(blank=True, null=True, verbose_name='Alamat Email')
    alamat = models.TextField(verbose_name='Alamat Lengkap')
    pekerjaan = models.CharField(max_length=100, blank=True, verbose_name='Pekerjaan')
    is_verified = models.BooleanField(default=True, verbose_name='Terverifikasi Admin')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['nama']
        verbose_name = 'Data Orang Tua / Wali'
        verbose_name_plural = 'Daftar Orang Tua / Wali'

    def __str__(self):
        return f"{self.id_orang_tua} - {self.nama}"

    @property
    def daftar_anak(self):
        return Santri.objects.filter(relasi_orang_tua__orang_tua=self)


class SantriOrangTua(models.Model):
    HUBUNGAN_CHOICES = (
        ('AYAH', 'Ayah Kandung'),
        ('IBU', 'Ibu Kandung'),
        ('WALI', 'Wali Santri'),
    )

    orang_tua = models.ForeignKey(OrangTua, on_delete=models.CASCADE, related_name='relasi_santri', verbose_name='Orang Tua / Wali')
    santri = models.ForeignKey(Santri, on_delete=models.CASCADE, related_name='relasi_orang_tua', verbose_name='Santri')
    hubungan = models.CharField(max_length=20, choices=HUBUNGAN_CHOICES, default='AYAH', verbose_name='Hubungan Keluarga')
    is_primary = models.BooleanField(default=False, verbose_name='Kontak Utama')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('orang_tua', 'santri')
        verbose_name = 'Relasi Santri & Orang Tua'
        verbose_name_plural = 'Daftar Relasi Santri & Orang Tua'

    def __str__(self):
        return f"{self.orang_tua.nama} ({self.get_hubungan_display()}) - {self.santri.nama_lengkap}"
