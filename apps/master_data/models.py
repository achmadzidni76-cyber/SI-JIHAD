from django.db import models
from django.conf import settings

class TahunAjaran(models.Model):
    SEMESTER_CHOICES = (
        ('GANJIL', 'Semester Ganjil'),
        ('GENAP', 'Semester Genap'),
    )
    nama = models.CharField(max_length=50, verbose_name='Nama Tahun Ajaran') # contoh: 2026/2027
    semester = models.CharField(max_length=10, choices=SEMESTER_CHOICES, default='GANJIL')
    tanggal_mulai = models.DateField(verbose_name='Tanggal Mulai')
    tanggal_selesai = models.DateField(verbose_name='Tanggal Selesai')
    is_active = models.BooleanField(default=False, verbose_name='Status Aktif')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-nama', '-semester']
        verbose_name = 'Tahun Ajaran'
        verbose_name_plural = 'Daftar Tahun Ajaran'
        unique_together = ('nama', 'semester')

    def __str__(self):
        active_tag = " [AKTIF]" if self.is_active else ""
        return f"{self.nama} ({self.get_semester_display()}){active_tag}"

    def save(self, *args, **kwargs):
        if self.is_active:
            # Set other active tahun ajaran to false
            TahunAjaran.objects.filter(is_active=True).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)


class Kelas(models.Model):
    nama_kelas = models.CharField(max_length=100, verbose_name='Nama Kelas') # misal: 1A Diniyah, 2B Wustha
    tingkat = models.CharField(max_length=50, verbose_name='Tingkat / Jenjang') # misal: Ula, Wustha, Ulya
    wali_kelas = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='kelas_diwalikan',
        verbose_name='Wali Kelas / Penanggung Jawab'
    )
    tahun_ajaran = models.ForeignKey(
        TahunAjaran,
        on_delete=models.CASCADE,
        related_name='daftar_kelas',
        verbose_name='Tahun Ajaran'
    )
    status = models.BooleanField(default=True, verbose_name='Status Aktif')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['tingkat', 'nama_kelas']
        verbose_name = 'Kelas'
        verbose_name_plural = 'Daftar Kelas'
        unique_together = ('nama_kelas', 'tahun_ajaran')

    def __str__(self):
        return f"{self.nama_kelas} ({self.tahun_ajaran.nama})"

    @property
    def total_santri(self):
        return self.santri_set.filter(status='AKTIF').count()


class Kamar(models.Model):
    nama_kamar = models.CharField(max_length=100, verbose_name='Nama Kamar') # misal: Al-Fatih 01
    gedung = models.CharField(max_length=100, verbose_name='Gedung / Asrama') # misal: Asrama Sunan Ampel (Putra)
    kapasitas = models.PositiveIntegerField(default=20, verbose_name='Kapasitas Maksimal')
    pengurus_kamar = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='kamar_dibina',
        verbose_name='Pengurus / Wali Kamar'
    )
    status = models.BooleanField(default=True, verbose_name='Status Aktif')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['gedung', 'nama_kamar']
        verbose_name = 'Kamar Santri'
        verbose_name_plural = 'Daftar Kamar'
        unique_together = ('nama_kamar', 'gedung')

    def __str__(self):
        return f"{self.nama_kamar} - {self.gedung}"

    @property
    def total_santri(self):
        return self.santri_set.filter(status='AKTIF').count()

    @property
    def sisa_kapasitas(self):
        return max(0, self.kapasitas - self.total_santri)
