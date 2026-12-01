from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q
from apps.pengumuman.models import Pengumuman, KategoriPengumuman
from apps.santri.models import Santri
from apps.kegiatan.models import Kegiatan
from apps.master_data.models import Kelas, Kamar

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

    return render(request, 'landing/index.html', {
        'latest_pengumuman': latest_pengumuman,
        'stats': stats,
    })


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
