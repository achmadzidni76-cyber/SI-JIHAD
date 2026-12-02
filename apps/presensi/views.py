import io
import qrcode
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.http import HttpResponse, JsonResponse
from django.db.models import Q
from apps.accounts.decorators import admin_required, pengurus_required, santri_required, log_audit
from apps.kegiatan.models import Kegiatan, JadwalKegiatan
from apps.santri.models import Santri
from apps.presensi.models import SesiPresensi, Presensi, PresensiLog
from apps.perizinan.models import Perizinan
from apps.notifikasi.models import Notifikasi


def _get_target_santri(kegiatan):
    qs = Santri.objects.filter(status='AKTIF')
    if kegiatan.target_peserta == 'KELAS_TERTENTU' and kegiatan.kelas_wajib.exists():
        qs = qs.filter(kelas__in=kegiatan.kelas_wajib.all())
    elif kegiatan.target_peserta == 'KAMAR_TERTENTU' and kegiatan.kamar_wajib.exists():
        qs = qs.filter(kamar__in=kegiatan.kamar_wajib.all())
    return qs


@pengurus_required
def sesi_presensi_list(request):
    status_filter = request.GET.get('status', '')
    qs = SesiPresensi.objects.select_related('kegiatan', 'jadwal', 'created_by').all()
    if status_filter:
        qs = qs.filter(status=status_filter)
    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    kegiatan_all = Kegiatan.objects.filter(status=True)
    jadwal_all = JadwalKegiatan.objects.select_related('kegiatan').filter(is_active=True, kegiatan__status=True)
    return render(request, 'presensi/sesi_list.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'status_choices': SesiPresensi.STATUS_CHOICES,
        'kegiatan_all': kegiatan_all,
        'jadwal_all': jadwal_all,
    })


@pengurus_required
def sesi_presensi_buka(request):
    if request.method == 'POST':
        kegiatan_id = request.POST.get('kegiatan')
        jadwal_id = request.POST.get('jadwal') or None
        tanggal_str = request.POST.get('tanggal')
        toleransi_menit = int(request.POST.get('toleransi_menit', 15) or 15)
        durasi_menit = int(request.POST.get('durasi_menit', 60) or 60)

        kegiatan = get_object_or_404(Kegiatan, pk=kegiatan_id)
        jadwal = get_object_or_404(JadwalKegiatan, pk=jadwal_id) if jadwal_id else None
        now = timezone.now()
        tanggal = timezone.datetime.strptime(tanggal_str, '%Y-%m-%d').date() if tanggal_str else timezone.localdate()

        sesi = SesiPresensi.objects.create(
            kegiatan=kegiatan,
            jadwal=jadwal,
            tanggal=tanggal,
            jam_buka=now,
            batas_tepat_waktu=now + timezone.timedelta(minutes=toleransi_menit),
            jam_tutup=now + timezone.timedelta(minutes=durasi_menit),
            status='DIBUKA',
            created_by=request.user
        )

        # Populate initial presensi rows for target santri (checking approved Perizinan!)
        target_santri = _get_target_santri(kegiatan)
        approved_izin = Perizinan.objects.filter(
            status='DISETUJUI',
            tanggal_mulai__lte=tanggal,
            tanggal_selesai__gte=tanggal,
            santri__in=target_santri
        )
        izin_map = {iz.santri_id: iz for iz in approved_izin}

        presensi_objs = []
        for s in target_santri:
            if s.id in izin_map:
                iz = izin_map[s.id]
                st = 'SAKIT' if iz.jenis_izin == 'SAKIT' else 'IZIN'
                presensi_objs.append(Presensi(
                    sesi=sesi, santri=s, status=st, metode='SISTEM',
                    keterangan=f"Otomatis dari perizinan #{iz.id}: {iz.alasan[:80]}"
                ))
            else:
                presensi_objs.append(Presensi(
                    sesi=sesi, santri=s, status='BELUM_PRESENSI', metode='SISTEM'
                ))
        Presensi.objects.bulk_create(presensi_objs, ignore_conflicts=True)

        log_audit(request.user, 'OPEN_SESSION', 'SesiPresensi', sesi.id, f"Membuka sesi presensi {sesi.kode_sesi} ({kegiatan.nama})", request)
        messages.success(request, f"Sesi presensi {kegiatan.nama} ({sesi.kode_sesi}) berhasil dibuka untuk {len(presensi_objs)} santri.")
        return redirect('monitoring_presensi_detail', sesi_id=sesi.id)
    return redirect('sesi_presensi_list')


@pengurus_required
def sesi_presensi_tutup(request, sesi_id):
    sesi = get_object_or_404(SesiPresensi, pk=sesi_id)
    if request.method == 'POST':
        # Set all remaining BELUM_PRESENSI to ALFA
        updated = Presensi.objects.filter(sesi=sesi, status='BELUM_PRESENSI').update(
            status='ALFA',
            keterangan='Otomatis ditetapkan Alfa saat sesi ditutup'
        )
        sesi.status = 'DIFINALISASI'
        sesi.jam_tutup = timezone.now()
        sesi.save(update_fields=['status', 'jam_tutup'])
        log_audit(request.user, 'CLOSE_SESSION', 'SesiPresensi', sesi.id, f"Menutup sesi {sesi.kode_sesi}, {updated} santri menjadi ALFA", request)
        messages.success(request, f"Sesi {sesi.kode_sesi} ditutup. {updated} santri yang belum presensi ditetapkan sebagai Alfa.")
    return redirect('monitoring_presensi_detail', sesi_id=sesi.id)


@pengurus_required
def sesi_presensi_refresh_qr(request, sesi_id):
    sesi = get_object_or_404(SesiPresensi, pk=sesi_id)
    sesi.refresh_qr_token()
    messages.success(request, "Token QR Code berhasil diperbarui (berlaku 15 menit).")
    return redirect('monitoring_presensi_detail', sesi_id=sesi.id)


@login_required
def generate_qr_image(request, token):
    img = qrcode.make(token)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return HttpResponse(buf.getvalue(), content_type='image/png')


@pengurus_required
def monitoring_presensi(request):
    sesi_id = request.GET.get('sesi')
    if sesi_id:
        return redirect('monitoring_presensi_detail', sesi_id=sesi_id)
    latest_sesi = SesiPresensi.objects.filter(status='DIBUKA').first() or SesiPresensi.objects.first()
    if latest_sesi:
        return redirect('monitoring_presensi_detail', sesi_id=latest_sesi.id)
    return render(request, 'presensi/monitoring.html', {'sesi': None, 'daftar_sesi': []})


@pengurus_required
def monitoring_presensi_detail(request, sesi_id):
    sesi = get_object_or_404(SesiPresensi.objects.select_related('kegiatan'), pk=sesi_id)
    status_filter = request.GET.get('status', '')
    q = request.GET.get('q', '').strip()

    daftar_presensi = Presensi.objects.filter(sesi=sesi).select_related('santri__kelas', 'santri__kamar')

    # Scope restriction for PENGURUS
    if request.user.role == 'PENGURUS' and not request.user.is_superuser:
        pengurus = getattr(request.user, 'pengurus_profile', None)
        if pengurus:
            if pengurus.tipe_pengurus == 'KAMAR' and pengurus.kamar_binaan.exists():
                daftar_presensi = daftar_presensi.filter(santri__kamar__in=pengurus.kamar_binaan.all())
            elif pengurus.tipe_pengurus == 'KELAS' and pengurus.kelas_binaan.exists():
                daftar_presensi = daftar_presensi.filter(santri__kelas__in=pengurus.kelas_binaan.all())

    if status_filter:
        daftar_presensi = daftar_presensi.filter(status=status_filter)
    if q:
        daftar_presensi = daftar_presensi.filter(Q(santri__nama_lengkap__icontains=q) | Q(santri__nis__icontains=q))

    daftar_sesi = SesiPresensi.objects.select_related('kegiatan').all()[:20]
    return render(request, 'presensi/monitoring.html', {
        'sesi': sesi,
        'daftar_sesi': daftar_sesi,
        'daftar_presensi': daftar_presensi,
        'status_filter': status_filter,
        'search': q,
        'status_choices': Presensi.STATUS_CHOICES,
    })


@pengurus_required
def pengurus_presensi_manual(request):
    sesi_aktif = SesiPresensi.objects.filter(status='DIBUKA').select_related('kegiatan')
    sesi_id = request.GET.get('sesi') or (sesi_aktif.first().id if sesi_aktif.exists() else None)
    sesi = SesiPresensi.objects.filter(pk=sesi_id).first() if sesi_id else None

    if request.method == 'POST' and sesi:
        presensi_id = request.POST.get('presensi_id')
        new_status = request.POST.get('status')
        alasan = request.POST.get('alasan', '').strip() or 'Input manual oleh petugas'
        presensi = get_object_or_404(Presensi, pk=presensi_id, sesi=sesi)
        old_status = presensi.status
        presensi.status = new_status
        presensi.metode = 'MANUAL_PENGURUS'
        presensi.waktu_presensi = timezone.now()
        presensi.keterangan = alasan
        presensi.dicatat_oleh = request.user
        presensi.save()

        PresensiLog.objects.create(
            presensi=presensi,
            status_sebelum=old_status,
            status_sesudah=new_status,
            alasan_perubahan=alasan,
            diubah_oleh=request.user
        )
        messages.success(request, f"Presensi {presensi.santri.nama_lengkap} diperbarui menjadi {presensi.get_status_display()}.")
        return redirect(f"{request.path}?sesi={sesi.id}")

    daftar_presensi = Presensi.objects.filter(sesi=sesi).select_related('santri__kelas', 'santri__kamar') if sesi else []
    if sesi and request.user.role == 'PENGURUS' and not request.user.is_superuser:
        pengurus = getattr(request.user, 'pengurus_profile', None)
        if pengurus:
            if pengurus.tipe_pengurus == 'KAMAR' and pengurus.kamar_binaan.exists():
                daftar_presensi = daftar_presensi.filter(santri__kamar__in=pengurus.kamar_binaan.all())
            elif pengurus.tipe_pengurus == 'KELAS' and pengurus.kelas_binaan.exists():
                daftar_presensi = daftar_presensi.filter(santri__kelas__in=pengurus.kelas_binaan.all())

    return render(request, 'presensi/presensi_manual.html', {
        'sesi_aktif': sesi_aktif,
        'sesi': sesi,
        'daftar_presensi': daftar_presensi,
        'status_choices': Presensi.STATUS_CHOICES,
    })


def _record_qr_attendance(sesi, santri, actor_user):
    """Record QR attendance for a santri in an open session and return (presensi, already_recorded)."""
    now = timezone.now()
    presensi, _ = Presensi.objects.get_or_create(sesi=sesi, santri=santri)
    if presensi.status in ('HADIR', 'TERLAMBAT'):
        return presensi, True

    old_status = presensi.status
    status_baru = 'HADIR' if now <= sesi.batas_tepat_waktu else 'TERLAMBAT'
    presensi.status = status_baru
    presensi.waktu_presensi = now
    presensi.metode = 'QR_SCAN'
    presensi.dicatat_oleh = actor_user
    if not presensi.keterangan:
        presensi.keterangan = 'Presensi via QR Code'
    presensi.save()

    if old_status != status_baru:
        PresensiLog.objects.create(
            presensi=presensi,
            status_sebelum=old_status,
            status_sesudah=status_baru,
            alasan_perubahan=f"Scan QR oleh {actor_user.get_full_name() or actor_user.username}",
            diubah_oleh=actor_user,
        )

    if status_baru == 'TERLAMBAT':
        for rel in santri.relasi_orang_tua.select_related('orang_tua__user').all():
            Notifikasi.objects.create(
                user=rel.orang_tua.user,
                judul=f"Keterlambatan: {santri.nama_lengkap}",
                pesan=f"{santri.nama_lengkap} tercatat TERLAMBAT pada kegiatan {sesi.kegiatan.nama} ({timezone.localtime(now).strftime('%H:%M WIB')}).",
                kategori='KETERLAMBATAN',
                tautan='/orang-tua/monitoring/'
            )

    return presensi, False


@pengurus_required
def petugas_scan_santri(request):
    """Halaman kamera scanner bagi Admin/Pengurus untuk memindai kartu QR unik masing-masing santri."""
    sesi_aktif = SesiPresensi.objects.filter(status='DIBUKA').select_related('kegiatan').order_by('-jam_buka')
    sesi_id = request.GET.get('sesi')
    sesi = None
    if sesi_id:
        sesi = sesi_aktif.filter(pk=sesi_id).first()
    if not sesi:
        sesi = sesi_aktif.first()

    recent_scans = []
    if sesi:
        recent_scans = (
            Presensi.objects.filter(sesi=sesi, status__in=['HADIR', 'TERLAMBAT'])
            .select_related('santri__kelas', 'santri__kamar')
            .order_by('-waktu_presensi')[:15]
        )

    return render(request, 'presensi/petugas_scan_santri.html', {
        'sesi_aktif': sesi_aktif,
        'sesi': sesi,
        'recent_scans': recent_scans,
    })


@pengurus_required
def petugas_submit_scan_santri(request):
    """Endpoint AJAX/POST untuk mencatat kehadiran santri dari hasil scan QR kartu santri."""
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', '')

    if request.method != 'POST':
        if is_ajax:
            return JsonResponse({'ok': False, 'message': 'Metode request harus POST.'}, status=405)
        return redirect('petugas_scan_santri')

    sesi_id = request.POST.get('sesi_id')
    qr_token = request.POST.get('qr_token', '').strip()

    if not sesi_id or not qr_token:
        msg = 'Sesi presensi dan kode QR santri wajib diisi.'
        if is_ajax:
            return JsonResponse({'ok': False, 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect('petugas_scan_santri')

    sesi = SesiPresensi.objects.filter(pk=sesi_id, status='DIBUKA').select_related('kegiatan').first()
    if not sesi:
        msg = 'Sesi presensi tidak ditemukan atau sudah ditutup.'
        if is_ajax:
            return JsonResponse({'ok': False, 'message': msg}, status=404)
        messages.error(request, msg)
        return redirect('petugas_scan_santri')

    santri = (
        Santri.objects.filter(status='AKTIF')
        .filter(Q(qr_code_token=qr_token) | Q(nis=qr_token))
        .select_related('kelas', 'kamar')
        .first()
    )
    if not santri:
        msg = 'QR Code atau NIS santri tidak dikenali / status santri tidak aktif.'
        if is_ajax:
            return JsonResponse({'ok': False, 'message': msg}, status=404)
        messages.error(request, msg)
        return redirect(f"/presensi/scan-santri/?sesi={sesi.id}")

    presensi, already_recorded = _record_qr_attendance(sesi, santri, request.user)
    waktu_str = timezone.localtime(presensi.waktu_presensi).strftime('%H:%M:%S WIB') if presensi.waktu_presensi else '-'

    if already_recorded:
        msg = f"{santri.nama_lengkap} sudah tercatat {presensi.get_status_display()} pada {waktu_str}."
    else:
        log_audit(
            request.user,
            'SCAN_SANTRI_QR',
            'Presensi',
            presensi.id,
            f"Petugas memindai QR {santri.nama_lengkap} ({santri.nis}) -> {presensi.status} pada sesi {sesi.kode_sesi}",
            request,
        )
        msg = f"Berhasil! {santri.nama_lengkap} tercatat {presensi.get_status_display()} ({waktu_str})."

    if is_ajax:
        return JsonResponse({
            'ok': True,
            'already_recorded': already_recorded,
            'status': presensi.status,
            'status_display': presensi.get_status_display(),
            'waktu': waktu_str,
            'message': msg,
            'santri': {
                'nama': santri.nama_lengkap,
                'nis': santri.nis,
                'kelas': santri.kelas.nama_kelas if santri.kelas else '-',
                'kamar': santri.kamar.nama_kamar if santri.kamar else '-',
            },
            'stats': {
                'hadir': sesi.total_hadir,
                'terlambat': sesi.total_terlambat,
                'belum': sesi.total_belum_presensi,
                'total': sesi.total_peserta,
            },
        })

    if already_recorded:
        messages.info(request, msg)
    else:
        messages.success(request, msg)
    return redirect(f"/presensi/scan-santri/?sesi={sesi.id}")


@santri_required
def santri_scan_qr(request):
    santri = getattr(request.user, 'santri_profile', None)
    if not santri:
        return redirect('profile')
    today = timezone.localdate()
    sesi_dibuka = SesiPresensi.objects.filter(status='DIBUKA', tanggal=today).select_related('kegiatan')
    return render(request, 'presensi/santri_scan_qr.html', {
        'santri': santri,
        'sesi_dibuka': sesi_dibuka,
    })


@santri_required
def submit_presensi_qr(request):
    if request.method != 'POST':
        return redirect('santri_scan_qr')

    santri = getattr(request.user, 'santri_profile', None)
    if not santri:
        messages.error(request, "Profil santri tidak ditemukan.")
        return redirect('santri_dashboard')

    qr_token = request.POST.get('qr_token', '').strip()
    sesi = SesiPresensi.objects.filter(qr_token=qr_token, status='DIBUKA').first()
    if not sesi:
        messages.error(request, "Token QR Code tidak valid atau sesi presensi sudah ditutup.")
        return redirect('santri_scan_qr')

    now = timezone.now()
    if sesi.qr_expired_at and now > sesi.qr_expired_at:
        messages.error(request, "Token QR Code sudah kedaluwarsa. Minta pengurus memperbarui QR.")
        return redirect('santri_scan_qr')

    presensi, already_recorded = _record_qr_attendance(sesi, santri, request.user)
    if already_recorded:
        messages.info(request, f"Anda sudah melakukan presensi untuk {sesi.kegiatan.nama}.")
        return redirect('santri_dashboard')

    messages.success(request, f"Presensi berhasil! Status Anda: {presensi.get_status_display()} untuk {sesi.kegiatan.nama}.")
    return redirect('santri_dashboard')


@santri_required
def santri_riwayat_presensi(request):
    santri = getattr(request.user, 'santri_profile', None)
    if not santri:
        return redirect('profile')
    status_filter = request.GET.get('status', '')
    qs = Presensi.objects.filter(santri=santri).select_related('sesi__kegiatan').order_by('-sesi__tanggal', '-waktu_presensi')
    if status_filter:
        qs = qs.filter(status=status_filter)
    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'presensi/santri_riwayat.html', {
        'santri': santri,
        'page_obj': page_obj,
        'status_filter': status_filter,
        'status_choices': Presensi.STATUS_CHOICES,
    })


@santri_required
def santri_jadwal(request):
    jadwal_list = JadwalKegiatan.objects.select_related('kegiatan', 'kegiatan__kategori').filter(is_active=True, kegiatan__status=True)
    return render(request, 'presensi/santri_jadwal.html', {'jadwal_list': jadwal_list})
