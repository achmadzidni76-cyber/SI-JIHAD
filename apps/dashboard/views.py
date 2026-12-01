import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Count, Q
from apps.accounts.decorators import admin_required, pengurus_required, santri_required, orang_tua_required
from apps.santri.models import Santri
from apps.pengurus.models import Pengurus
from apps.orang_tua.models import OrangTua, SantriOrangTua
from apps.master_data.models import Kelas, Kamar, TahunAjaran
from apps.kegiatan.models import Kegiatan, JadwalKegiatan
from apps.presensi.models import SesiPresensi, Presensi
from apps.perizinan.models import Perizinan
from apps.pengumuman.models import Pengumuman

@admin_required
def admin_dashboard(request):
    today = timezone.localdate()
    
    # 1. Total Counts
    total_santri_aktif = Santri.objects.filter(status='AKTIF').count()
    total_pengurus = Pengurus.objects.filter(status=True).count()
    total_orang_tua = OrangTua.objects.count()
    total_kelas = Kelas.objects.filter(status=True).count()
    total_kamar = Kamar.objects.filter(status=True).count()
    total_kegiatan = Kegiatan.objects.filter(status=True).count()
    
    # 2. Today's Attendance breakdown across all sessions today
    today_sessions = SesiPresensi.objects.filter(tanggal=today)
    today_presensi = Presensi.objects.filter(sesi__tanggal=today)
    
    hadir_hari_ini = today_presensi.filter(status='HADIR').count()
    terlambat_hari_ini = today_presensi.filter(status='TERLAMBAT').count()
    izin_hari_ini = today_presensi.filter(status='IZIN').count()
    sakit_hari_ini = today_presensi.filter(status='SAKIT').count()
    alfa_hari_ini = today_presensi.filter(status='ALFA').count()
    belum_hari_ini = today_presensi.filter(status='BELUM_PRESENSI').count()
    total_absen_hari_ini = hadir_hari_ini + terlambat_hari_ini + izin_hari_ini + sakit_hari_ini + alfa_hari_ini
    
    # 3. Weekly attendance trend (Last 7 days)
    labels_mingguan = []
    data_hadir_mingguan = []
    data_terlambat_mingguan = []
    data_alfa_mingguan = []
    
    for i in range(6, -1, -1):
        target_date = today - timezone.timedelta(days=i)
        day_name = target_date.strftime('%a, %d %b')
        labels_mingguan.append(day_name)
        
        day_qs = Presensi.objects.filter(sesi__tanggal=target_date)
        data_hadir_mingguan.append(day_qs.filter(status='HADIR').count())
        data_terlambat_mingguan.append(day_qs.filter(status='TERLAMBAT').count())
        data_alfa_mingguan.append(day_qs.filter(status='ALFA').count())

    # 4. Recent activities & sessions
    sesi_terbaru = SesiPresensi.objects.select_related('kegiatan').order_by('-created_at')[:5]
    perizinan_menunggu = Perizinan.objects.filter(status='MENUNGGU').select_related('santri')[:5]
    presensi_terbaru = Presensi.objects.select_related('santri', 'sesi__kegiatan').order_by('-updated_at')[:8]

    context = {
        'total_santri_aktif': total_santri_aktif,
        'total_pengurus': total_pengurus,
        'total_orang_tua': total_orang_tua,
        'total_kelas': total_kelas,
        'total_kamar': total_kamar,
        'total_kegiatan': total_kegiatan,
        
        'hadir_hari_ini': hadir_hari_ini,
        'terlambat_hari_ini': terlambat_hari_ini,
        'izin_hari_ini': izin_hari_ini,
        'sakit_hari_ini': sakit_hari_ini,
        'alfa_hari_ini': alfa_hari_ini,
        'belum_hari_ini': belum_hari_ini,
        'total_absen_hari_ini': total_absen_hari_ini,
        
        'sesi_terbaru': sesi_terbaru,
        'perizinan_menunggu': perizinan_menunggu,
        'presensi_terbaru': presensi_terbaru,
        
        'labels_mingguan_json': json.dumps(labels_mingguan),
        'data_hadir_mingguan_json': json.dumps(data_hadir_mingguan),
        'data_terlambat_mingguan_json': json.dumps(data_terlambat_mingguan),
        'data_alfa_mingguan_json': json.dumps(data_alfa_mingguan),
        
        'doughnut_data_json': json.dumps([
            hadir_hari_ini,
            terlambat_hari_ini,
            izin_hari_ini,
            sakit_hari_ini,
            alfa_hari_ini
        ]),
    }
    return render(request, 'dashboard/admin_dashboard.html', context)


@pengurus_required
def pengurus_dashboard(request):
    pengurus = getattr(request.user, 'pengurus_profile', None)
    today = timezone.localdate()
    
    # Filter santri in pengurus responsibility if assigned, otherwise all
    santri_qs = Santri.objects.filter(status='AKTIF')
    if pengurus and pengurus.tipe_pengurus == 'KAMAR' and pengurus.kamar_binaan.exists():
        santri_qs = santri_qs.filter(kamar__in=pengurus.kamar_binaan.all())
    elif pengurus and pengurus.tipe_pengurus == 'KELAS' and pengurus.kelas_binaan.exists():
        santri_qs = santri_qs.filter(kelas__in=pengurus.kelas_binaan.all())
        
    total_santri_binaan = santri_qs.count()
    
    # Today's attendance for these santri
    today_presensi = Presensi.objects.filter(sesi__tanggal=today, santri__in=santri_qs)
    hadir_count = today_presensi.filter(status='HADIR').count()
    terlambat_count = today_presensi.filter(status='TERLAMBAT').count()
    izin_count = today_presensi.filter(status='IZIN').count()
    sakit_count = today_presensi.filter(status='SAKIT').count()
    alfa_count = today_presensi.filter(status='ALFA').count()
    belum_count = today_presensi.filter(status='BELUM_PRESENSI').count()

    sesi_aktif = SesiPresensi.objects.filter(status__in=['DRAFT', 'DIBUKA']).order_by('-jam_buka')[:5]
    perizinan_pending = Perizinan.objects.filter(status='MENUNGGU', santri__in=santri_qs)[:5]

    context = {
        'pengurus': pengurus,
        'total_santri_binaan': total_santri_binaan,
        'hadir_count': hadir_count,
        'terlambat_count': terlambat_count,
        'izin_count': izin_count,
        'sakit_count': sakit_count,
        'alfa_count': alfa_count,
        'belum_count': belum_count,
        'sesi_aktif': sesi_aktif,
        'perizinan_pending': perizinan_pending,
    }
    return render(request, 'dashboard/pengurus_dashboard.html', context)


@santri_required
def santri_dashboard(request):
    santri = getattr(request.user, 'santri_profile', None)
    if not santri:
        # Fallback if user is santri but no profile attached
        return redirect('profile')

    today = timezone.localdate()
    # Today's sessions applicable for santri
    presensi_hari_ini = Presensi.objects.filter(
        santri=santri,
        sesi__tanggal=today
    ).select_related('sesi__kegiatan')

    # Total overall stats for this santri
    total_record = Presensi.objects.filter(santri=santri).count()
    total_hadir = Presensi.objects.filter(santri=santri, status='HADIR').count()
    total_terlambat = Presensi.objects.filter(santri=santri, status='TERLAMBAT').count()
    total_izin = Presensi.objects.filter(santri=santri, status='IZIN').count()
    total_sakit = Presensi.objects.filter(santri=santri, status='SAKIT').count()
    total_alfa = Presensi.objects.filter(santri=santri, status='ALFA').count()

    persentase_kehadiran = 0
    if total_record > 0:
        persentase_kehadiran = round(((total_hadir + total_terlambat) / total_record) * 100, 1)

    riwayat_terakhir = Presensi.objects.filter(santri=santri).select_related('sesi__kegiatan').order_by('-sesi__tanggal', '-waktu_presensi')[:6]
    
    # Active sessions available for QR scan right now
    sesi_dibuka = SesiPresensi.objects.filter(status='DIBUKA', tanggal=today)

    context = {
        'santri': santri,
        'presensi_hari_ini': presensi_hari_ini,
        'total_record': total_record,
        'total_hadir': total_hadir,
        'total_terlambat': total_terlambat,
        'total_izin': total_izin,
        'total_sakit': total_sakit,
        'total_alfa': total_alfa,
        'persentase_kehadiran': persentase_kehadiran,
        'riwayat_terakhir': riwayat_terakhir,
        'sesi_dibuka': sesi_dibuka,
    }
    return render(request, 'dashboard/santri_dashboard.html', context)


@orang_tua_required
def orang_tua_dashboard(request):
    orang_tua = getattr(request.user, 'orang_tua_profile', None)
    if not orang_tua:
        return redirect('profile')

    daftar_relasi = SantriOrangTua.objects.filter(orang_tua=orang_tua).select_related('santri__kelas', 'santri__kamar')
    
    # Check if a specific child is selected in GET, or default to first
    child_id = request.GET.get('santri_id')
    selected_santri = None
    if child_id:
        relasi = daftar_relasi.filter(santri_id=child_id).first()
        if relasi:
            selected_santri = relasi.santri
            
    if not selected_santri and daftar_relasi.exists():
        selected_santri = daftar_relasi.first().santri

    today = timezone.localdate()
    presensi_hari_ini = []
    persentase_kehadiran = 0
    total_hadir = 0
    total_terlambat = 0
    total_izin = 0
    total_sakit = 0
    total_alfa = 0
    riwayat_presensi = []

    if selected_santri:
        presensi_hari_ini = Presensi.objects.filter(
            santri=selected_santri,
            sesi__tanggal=today
        ).select_related('sesi__kegiatan')

        total_record = Presensi.objects.filter(santri=selected_santri).count()
        total_hadir = Presensi.objects.filter(santri=selected_santri, status='HADIR').count()
        total_terlambat = Presensi.objects.filter(santri=selected_santri, status='TERLAMBAT').count()
        total_izin = Presensi.objects.filter(santri=selected_santri, status='IZIN').count()
        total_sakit = Presensi.objects.filter(santri=selected_santri, status='SAKIT').count()
        total_alfa = Presensi.objects.filter(santri=selected_santri, status='ALFA').count()

        if total_record > 0:
            persentase_kehadiran = round(((total_hadir + total_terlambat) / total_record) * 100, 1)

        riwayat_presensi = Presensi.objects.filter(
            santri=selected_santri
        ).select_related('sesi__kegiatan').order_by('-sesi__tanggal', '-waktu_presensi')[:10]

    context = {
        'orang_tua': orang_tua,
        'daftar_relasi': daftar_relasi,
        'selected_santri': selected_santri,
        'presensi_hari_ini': presensi_hari_ini,
        'persentase_kehadiran': persentase_kehadiran,
        'total_hadir': total_hadir,
        'total_terlambat': total_terlambat,
        'total_izin': total_izin,
        'total_sakit': total_sakit,
        'total_alfa': total_alfa,
        'riwayat_presensi': riwayat_presensi,
    }
    return render(request, 'dashboard/orang_tua_dashboard.html', context)
