import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.kegiatan.models import Kegiatan, JadwalKegiatan
from apps.santri.models import Santri

class SesiPresensi(models.Model):
    STATUS_CHOICES = (
        ('DRAFT', 'Draft / Belum Dibuka'),
        ('DIBUKA', 'Sesi Dibuka (Presensi Aktif)'),
        ('DITUTUP', 'Sesi Ditutup'),
        ('DIFINALISASI', 'Difinalisasi (Alfa Ditetapkan)'),
    )

    kegiatan = models.ForeignKey(Kegiatan, on_delete=models.CASCADE, related_name='sesi_presensi_set', verbose_name='Kegiatan')
    jadwal = models.ForeignKey(JadwalKegiatan, on_delete=models.SET_NULL, null=True, blank=True, related_name='sesi_presensi_set', verbose_name='Jadwal Acuan')
    kode_sesi = models.CharField(max_length=50, unique=True, verbose_name='Kode Unik Sesi')
    tanggal = models.DateField(default=timezone.now, verbose_name='Tanggal Pelaksanaan')
    
    jam_buka = models.DateTimeField(verbose_name='Waktu Sesi Dibuka')
    batas_tepat_waktu = models.DateTimeField(verbose_name='Batas Toleransi Tepat Waktu')
    jam_tutup = models.DateTimeField(verbose_name='Waktu Sesi Ditutup')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT', verbose_name='Status Sesi')
    qr_token = models.CharField(max_length=64, unique=True, blank=True, verbose_name='Token Dinamis QR Code')
    qr_expired_at = models.DateTimeField(null=True, blank=True, verbose_name='Masa Berlaku Token QR')
    
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='sesi_dibuat', verbose_name='Dibuat Oleh')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-tanggal', '-jam_buka']
        verbose_name = 'Sesi Presensi'
        verbose_name_plural = 'Daftar Sesi Presensi'

    def __str__(self):
        return f"{self.kode_sesi} - {self.kegiatan.nama} ({self.tanggal.strftime('%d/%m/%Y')}) [{self.get_status_display()}]"

    def refresh_qr_token(self):
        self.qr_token = uuid.uuid4().hex
        self.qr_expired_at = timezone.now() + timezone.timedelta(minutes=15)
        self.save(update_fields=['qr_token', 'qr_expired_at'])

    def save(self, *args, **kwargs):
        if not self.kode_sesi:
            now_str = timezone.now().strftime('%Y%m%d%H%M%S')
            self.kode_sesi = f"SESI-{now_str}-{uuid.uuid4().hex[:4].upper()}"
        if not self.qr_token:
            self.qr_token = uuid.uuid4().hex
            self.qr_expired_at = timezone.now() + timezone.timedelta(hours=2)
        super().save(*args, **kwargs)

    @property
    def total_peserta(self):
        return self.daftar_presensi.count()

    @property
    def total_hadir(self):
        return self.daftar_presensi.filter(status='HADIR').count()

    @property
    def total_terlambat(self):
        return self.daftar_presensi.filter(status='TERLAMBAT').count()

    @property
    def total_izin(self):
        return self.daftar_presensi.filter(status='IZIN').count()

    @property
    def total_sakit(self):
        return self.daftar_presensi.filter(status='SAKIT').count()

    @property
    def total_alfa(self):
        return self.daftar_presensi.filter(status='ALFA').count()

    @property
    def total_belum_presensi(self):
        return self.daftar_presensi.filter(status='BELUM_PRESENSI').count()


class Presensi(models.Model):
    STATUS_CHOICES = (
        ('HADIR', 'Hadir Tepat Waktu'),
        ('TERLAMBAT', 'Terlambat'),
        ('IZIN', 'Izin'),
        ('SAKIT', 'Sakit'),
        ('ALFA', 'Alfa (Tanpa Keterangan)'),
        ('BELUM_PRESENSI', 'Belum Presensi (Sedang Berlangsung)'),
    )

    METODE_CHOICES = (
        ('QR_SCAN', 'Pindai QR Santri / Mandiri'),
        ('MANUAL_PENGURUS', 'Presensi Manual oleh Pengurus/Admin'),
        ('SISTEM', 'Otomatisasi Sistem'),
    )

    sesi = models.ForeignKey(SesiPresensi, on_delete=models.CASCADE, related_name='daftar_presensi', verbose_name='Sesi Presensi')
    santri = models.ForeignKey(Santri, on_delete=models.CASCADE, related_name='riwayat_presensi', verbose_name='Santri')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='BELUM_PRESENSI', verbose_name='Status Kehadiran')
    waktu_presensi = models.DateTimeField(null=True, blank=True, verbose_name='Waktu Presensi Dilakukan')
    metode = models.CharField(max_length=20, choices=METODE_CHOICES, default='QR_SCAN', verbose_name='Metode Presensi')
    keterangan = models.TextField(blank=True, verbose_name='Catatan / Alasan')
    dicatat_oleh = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='presensi_dicatat', verbose_name='Dicatat / Diverifikasi Oleh')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['santri__nama_lengkap']
        verbose_name = 'Presensi Santri'
        verbose_name_plural = 'Daftar Presensi Santri'
        unique_together = ('sesi', 'santri')

    def __str__(self):
        return f"{self.santri.nama_lengkap} - {self.sesi.kegiatan.nama} [{self.get_status_display()}]"


class PresensiLog(models.Model):
    presensi = models.ForeignKey(Presensi, on_delete=models.CASCADE, related_name='audit_logs', verbose_name='Catatan Presensi')
    status_sebelum = models.CharField(max_length=30, verbose_name='Status Sebelum Perubahan')
    status_sesudah = models.CharField(max_length=30, verbose_name='Status Sesudah Perubahan')
    alasan_perubahan = models.TextField(verbose_name='Alasan Perubahan Status')
    diubah_oleh = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name='Diubah Oleh')
    waktu_perubahan = models.DateTimeField(auto_now_add=True, verbose_name='Waktu Perubahan')

    class Meta:
        ordering = ['-waktu_perubahan']
        verbose_name = 'Log Perubahan Presensi'
        verbose_name_plural = 'Audit Log Perubahan Presensi'

    def __str__(self):
        return f"Log Presensi #{self.presensi.id}: {self.status_sebelum} -> {self.status_sesudah} oleh {self.diubah_oleh}"
