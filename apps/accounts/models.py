from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Administrator Sistem'),
        ('PENGURUS', 'Pengurus Pesantren'),
        ('SANTRI', 'Santri'),
        ('ORANG_TUA', 'Orang Tua / Wali Santri'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='ADMIN', verbose_name='Peran Pengguna')
    phone_number = models.CharField(max_length=20, blank=True, null=True, verbose_name='Nomor WhatsApp/Telepon')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name='Foto Profil')
    must_change_password = models.BooleanField(default=False, verbose_name='Wajib Ubah Kata Sandi')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Pengguna'
        verbose_name_plural = 'Daftar Pengguna'

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    @property
    def is_admin(self):
        return self.role == 'ADMIN' or self.is_superuser

    @property
    def is_pengurus(self):
        return self.role == 'PENGURUS'

    @property
    def is_santri(self):
        return self.role == 'SANTRI'

    @property
    def is_orang_tua(self):
        return self.role == 'ORANG_TUA'


class AuditLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    action = models.CharField(max_length=50, verbose_name='Aksi') # LOGIN, LOGOUT, CREATE, UPDATE, DELETE, VERIFY
    model_name = models.CharField(max_length=100, verbose_name='Modul/Tabel')
    object_id = models.CharField(max_length=100, blank=True, null=True, verbose_name='ID Objek')
    details = models.TextField(verbose_name='Keterangan Detail')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='Alamat IP')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='Waktu Kejadian')

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Log Aktivitas'
        verbose_name_plural = 'Audit Log Aktivitas'

    def __str__(self):
        user_str = self.user.username if self.user else 'Anonim'
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M')}] {user_str} - {self.action} on {self.model_name}"


class LoginHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='login_histories')
    username_attempted = models.CharField(max_length=150, verbose_name='Username yang Dicoba')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='Alamat IP')
    user_agent = models.TextField(blank=True, verbose_name='User Agent')
    status = models.CharField(max_length=20, choices=(('SUCCESS', 'Berhasil'), ('FAILED', 'Gagal')), verbose_name='Status')
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name='Waktu Percobaan')

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Riwayat Login'
        verbose_name_plural = 'Riwayat Login'

    def __str__(self):
        return f"{self.username_attempted} - {self.status} ({self.timestamp.strftime('%Y-%m-%d %H:%M')})"
