from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from apps.pengumuman.models import Pengumuman, KategoriPengumuman
from apps.santri.models import Santri
from apps.kegiatan.models import Kegiatan
from apps.master_data.models import Kelas, Kamar
from apps.presensi.models import SesiPresensi, Presensi


def _format_pct(value, total):
    """Format percentage cleanly without trailing .0 for whole numbers."""
    if not total:
        return "0"
    pct = round((value / total) * 100, 1)
    return str(int(pct)) if pct.is_integer() else str(pct)


def _get_live_presensi_data(user, requested_sesi_id=None):
    """Build live attendance summary from active (DIBUKA) or latest SesiPresensi."""
    active_sessions = list(
        SesiPresensi.objects.filter(status='DIBUKA')
        .select_related('kegiatan')
        .order_by('-jam_buka')
    )

    sesi = None
    if requested_sesi_id:
        try:
            req_id = int(requested_sesi_id)
            sesi = next((s for s in active_sessions if s.id == req_id), None)
            if not sesi:
                sesi = (
                    SesiPresensi.objects.filter(pk=req_id)
                    .select_related('kegiatan')
                    .first()
                )
        except (TypeError, ValueError):
            sesi = None

    if not sesi and active_sessions:
        sesi = active_sessions[0]

    if not sesi:
        sesi = (
            SesiPresensi.objects.select_related('kegiatan')
            .order_by('-tanggal', '-jam_buka')
            .first()
        )

    active_sessions_meta = [
        {
            'id': s.id,
            'nama_kegiatan': s.kegiatan.nama,
            'kode_sesi': s.kode_sesi,
        }
        for s in active_sessions
    ]

    if not sesi:
        return {
            'has_session': False,
            'sesi_id': None,
            'is_active': False,
            'active_count': 0,
            'active_sessions': [],
            'status': 'NONE',
            'header_label': 'SISTEM PRESENSI',
            'nama_kegiatan': 'Belum Ada Sesi Presensi',
            'badge_text': 'MENUNGGU JADWAL',
            'kode_sesi': '-',
            'tanggal_str': timezone.localtime(timezone.now()).strftime('%d %b %Y'),
            'waktu_str': 'Belum ada sesi dibuka',
            'total_peserta': 0,
            'hadir_count': 0,
            'terlambat_count': 0,
            'izin_sakit_count': 0,
            'sudah_presensi_count': 0,
            'pct_hadir': '0',
            'pct_terlambat': '0',
            'pct_izin_sakit': '0',
            'qr_image_url': None,
            'monitoring_url': None,
            'santri_status': None,
            'santri_status_label': None,
        }

    counts_qs = Presensi.objects.filter(sesi=sesi).values('status').annotate(jumlah=Count('id'))
    counts = {row['status']: row['jumlah'] for row in counts_qs}

    total_peserta = sum(counts.values())
    hadir_count = counts.get('HADIR', 0)
    terlambat_count = counts.get('TERLAMBAT', 0)
    izin_sakit_count = counts.get('IZIN', 0) + counts.get('SAKIT', 0)
    sudah_presensi_count = hadir_count + terlambat_count + izin_sakit_count

    is_active = sesi.status == 'DIBUKA'
    if is_active:
        header_label = 'SISTEM PRESENSI AKTIF'
        badge_text = 'SEDANG BUKA'
    elif sesi.status == 'DRAFT':
        header_label = 'JADWAL PRESENSI BERIKUTNYA'
        badge_text = 'BELUM DIBUKA'
    else:
        header_label = 'SESI PRESENSI TERAKHIR'
        badge_text = 'SELESAI'

    jam_buka_local = timezone.localtime(sesi.jam_buka)
    jam_tutup_local = timezone.localtime(sesi.jam_tutup)

    is_manager = bool(
        user.is_authenticated and (getattr(user, 'is_superuser', False) or getattr(user, 'role', None) in ('ADMIN', 'PENGURUS'))
    )
    qr_image_url = reverse('generate_qr_image', args=[sesi.qr_token]) if (is_manager and is_active and sesi.qr_token) else None
    monitoring_url = reverse('monitoring_presensi_detail', args=[sesi.id]) if is_manager else None

    santri_status = None
    santri_status_label = None
    if user.is_authenticated and getattr(user, 'role', None) == 'SANTRI':
        santri_profile = getattr(user, 'santri_profile', None)
        if santri_profile:
            presensi_obj = Presensi.objects.filter(sesi=sesi, santri=santri_profile).first()
            if presensi_obj:
                santri_status = presensi_obj.status
                santri_status_label = presensi_obj.get_status_display()

    return {
        'has_session': True,
        'sesi_id': sesi.id,
        'is_active': is_active,
        'active_count': len(active_sessions),
        'active_sessions': active_sessions_meta,
        'status': sesi.status,
        'header_label': header_label,
        'nama_kegiatan': sesi.kegiatan.nama,
        'badge_text': badge_text,
        'kode_sesi': sesi.kode_sesi,
        'tanggal_str': sesi.tanggal.strftime('%d %b %Y'),
        'waktu_str': f"{jam_buka_local.strftime('%H:%M')} - {jam_tutup_local.strftime('%H:%M')} WIB",
        'total_peserta': total_peserta,
        'hadir_count': hadir_count,
        'terlambat_count': terlambat_count,
        'izin_sakit_count': izin_sakit_count,
        'sudah_presensi_count': sudah_presensi_count,
        'pct_hadir': _format_pct(hadir_count, total_peserta),
        'pct_terlambat': _format_pct(terlambat_count, total_peserta),
        'pct_izin_sakit': _format_pct(izin_sakit_count, total_peserta),
        'qr_image_url': qr_image_url,
        'monitoring_url': monitoring_url,
        'santri_status': santri_status,
        'santri_status_label': santri_status_label,
    }


def landing_home(request):
    # Fetch latest public announcements (published & not expired)
    latest_pengumuman = Pengumuman.objects.filter(
        tipe_visibilitas='PUBLIK',
        status='DIPUBLIKASIKAN'
    ).select_related('kategori')[:6]

    # Live statistics
    stats = {
        'total_santri': Santri.objects.filter(status='AKTIF').count(),
        'total_kegiatan': Kegiatan.objects.filter(status=True).count(),
        'total_kelas': Kelas.objects.filter(status=True).count(),
        'total_kamar': Kamar.objects.filter(status=True).count(),
    }

    live_presensi = _get_live_presensi_data(request.user, request.GET.get('sesi_id'))

    return render(request, 'landing/index.html', {
        'latest_pengumuman': latest_pengumuman,
        'stats': stats,
        'live_presensi': live_presensi,
    })


def live_presensi_api(request):
    """Public non-sensitive JSON endpoint for real-time landing page attendance widget."""
    data = _get_live_presensi_data(request.user, request.GET.get('sesi_id'))
    return JsonResponse(data)


def public_pengumuman_list(request):
    search_query = request.GET.get('q', '').strip()
    kategori_slug = request.GET.get('kategori', '')

    pengumuman_qs = Pengumuman.objects.filter(
        tipe_visibilitas='PUBLIK',
        status='DIPUBLIKASIKAN'
    ).select_related('kategori', 'penulis')

    if search_query:
        pengumuman_qs = pengumuman_qs.filter(
            Q(judul__icontains=search_query) |
            Q(ringkasan__icontains=search_query) |
            Q(isi__icontains=search_query)
        )

    if kategori_slug:
        pengumuman_qs = pengumuman_qs.filter(kategori__slug=kategori_slug)

    kategori_list = KategoriPengumuman.objects.all()

    paginator = Paginator(pengumuman_qs, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'landing/pengumuman_list.html', {
        'page_obj': page_obj,
        'kategori_list': kategori_list,
        'search_query': search_query,
        'selected_kategori': kategori_slug,
    })


def public_pengumuman_detail(request, slug):
    pengumuman = get_object_or_404(
        Pengumuman,
        slug=slug,
        tipe_visibilitas='PUBLIK',
        status='DIPUBLIKASIKAN'
    )
    # Increment view counter safely
    Pengumuman.objects.filter(id=pengumuman.id).update(view_count=pengumuman.view_count + 1)
    pengumuman.view_count += 1

    # Related announcements
    related_pengumuman = Pengumuman.objects.filter(
        tipe_visibilitas='PUBLIK',
        status='DIPUBLIKASIKAN',
        kategori=pengumuman.kategori
    ).exclude(id=pengumuman.id)[:4]

    return render(request, 'landing/pengumuman_detail.html', {
        'pengumuman': pengumuman,
        'related_pengumuman': related_pengumuman,
    })


def _render_error(request, status_code, title, message, icon):
    return render(request, 'error.html', {
        'error_code': status_code,
        'error_title': title,
        'error_message': message,
        'error_icon': icon,
    }, status=status_code)


def error_400(request, exception=None):
    return _render_error(
        request, 400,
        'Permintaan Tidak Valid',
        'Server tidak dapat memproses permintaan Anda karena format data tidak sesuai atau rusak. Silakan periksa kembali dan coba lagi.',
        'bi-exclamation-circle-fill',
    )


def error_403(request, exception=None):
    return _render_error(
        request, 403,
        'Akses Ditolak',
        'Anda tidak memiliki hak akses untuk membuka halaman atau melakukan tindakan ini.',
        'bi-shield-lock-fill',
    )


def error_404(request, exception=None):
    return _render_error(
        request, 404,
        'Halaman Tidak Ditemukan',
        'Halaman atau data yang Anda cari tidak tersedia, telah dipindahkan, atau alamat URL yang dimasukkan salah.',
        'bi-compass',
    )


def error_500(request):
    return _render_error(
        request, 500,
        'Terjadi Gangguan pada Server',
        'Maaf, sistem mengalami kendala internal saat memproses permintaan Anda. Tim administrator akan segera menanganinya.',
        'bi-gear-wide-connected',
    )


def csrf_failure_view(request, reason=""):
    return _render_error(
        request, 403,
        'Sesi Keamanan Kedaluwarsa (403 CSRF)',
        'Token keamanan formulir tidak valid atau sesi Anda telah kedaluwarsa. Silakan muat ulang halaman dan coba lagi.',
        'bi-shield-exclamation',
    )
