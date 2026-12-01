from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.utils import timezone
from apps.master_data.models import Kelas, Kamar

class KategoriPengumuman(models.Model):
    nama = models.CharField(max_length=100, unique=True, verbose_name='Nama Kategori')
    slug = models.SlugField(max_length=120, unique=True, blank=True, verbose_name='URL Slug')
    deskripsi = models.TextField(blank=True, verbose_name='Deskripsi Kategori')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Kategori Pengumuman'
        verbose_name_plural = 'Kategori Pengumuman'

    def __str__(self):
        return self.nama

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nama)
        super().save(*args, **kwargs)


class Pengumuman(models.Model):
    VISIBILITAS_CHOICES = (
        ('PUBLIK', 'Publik (Dapat diakses siapapun tanpa login)'),
        ('INTERNAL', 'Internal (Hanya pengguna terautentikasi)'),
    )

    TARGET_ROLE_CHOICES = (
        ('SEMUA', 'Semua Pengguna Internal'),
        ('PENGURUS', 'Khusus Pengurus'),
        ('SANTRI', 'Khusus Santri'),
        ('ORANG_TUA', 'Khusus Orang Tua / Wali'),
    )

    STATUS_CHOICES = (
        ('DRAFT', 'Draft'),
        ('TERJADWAL', 'Terjadwal'),
        ('DIPUBLIKASIKAN', 'Dipublikasikan'),
        ('DIARSIPKAN', 'Diarsipkan'),
    )

    judul = models.CharField(max_length=200, verbose_name='Judul Pengumuman')
    slug = models.SlugField(max_length=250, unique=True, blank=True, verbose_name='URL Slug')
    kategori = models.ForeignKey(KategoriPengumuman, on_delete=models.PROTECT, related_name='daftar_pengumuman', verbose_name='Kategori Pengumuman')
    poster = models.ImageField(upload_to='pengumuman/', blank=True, null=True, verbose_name='Poster / Gambar Sampul')
    ringkasan = models.TextField(verbose_name='Ringkasan Singkat')
    isi = models.TextField(verbose_name='Isi Lengkap Pengumuman')
    
    tipe_visibilitas = models.CharField(max_length=20, choices=VISIBILITAS_CHOICES, default='PUBLIK', verbose_name='Tipe Visibilitas')
    target_role = models.CharField(max_length=20, choices=TARGET_ROLE_CHOICES, default='SEMUA', blank=True, verbose_name='Sasaran Pengguna (Internal)')
    target_kelas = models.ForeignKey(Kelas, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Target Kelas Khusus')
    target_kamar = models.ForeignKey(Kamar, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Target Kamar Khusus')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT', verbose_name='Status Publikasi')
    is_penting = models.BooleanField(default=False, verbose_name='Tandai Penting (Highlight)')
    tanggal_publikasi = models.DateTimeField(default=timezone.now, verbose_name='Tanggal & Jam Publikasi')
    tanggal_berakhir = models.DateTimeField(null=True, blank=True, verbose_name='Tanggal Berakhir Tayang')
    
    penulis = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='pengumuman_dibuat', verbose_name='Penulis')
    view_count = models.PositiveIntegerField(default=0, verbose_name='Jumlah Pembaca')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_penting', '-tanggal_publikasi']
        verbose_name = 'Pengumuman'
        verbose_name_plural = 'Daftar Pengumuman'

    def __str__(self):
        return f"[{self.get_tipe_visibilitas_display()}] {self.judul} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.judul)
            unique_slug = base_slug
            num = 1
            while Pengumuman.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{base_slug}-{num}"
                num += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)

    @property
    def is_currently_active(self):
        now = timezone.now()
        if self.status != 'DIPUBLIKASIKAN':
            return False
        if self.tanggal_publikasi > now:
            return False
        if self.tanggal_berakhir and self.tanggal_berakhir < now:
            return False
        return True
