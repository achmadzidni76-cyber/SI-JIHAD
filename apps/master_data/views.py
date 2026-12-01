from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from apps.accounts.decorators import admin_required, log_audit
from apps.accounts.models import User
from apps.master_data.models import TahunAjaran, Kelas, Kamar

# --- TAHUN AJARAN ---
@admin_required
def tahun_ajaran_list(request):
    if request.method == 'POST':
        nama = request.POST.get('nama', '').strip()
        semester = request.POST.get('semester', 'GANJIL')
        tanggal_mulai = request.POST.get('tanggal_mulai')
        tanggal_selesai = request.POST.get('tanggal_selesai')
        is_active = request.POST.get('is_active') == 'on'

        if not nama or not tanggal_mulai or not tanggal_selesai:
            messages.error(request, "Harap lengkapi semua bidang isian Tahun Ajaran.")
        else:
            ta = TahunAjaran.objects.create(
                nama=nama,
                semester=semester,
                tanggal_mulai=tanggal_mulai,
                tanggal_selesai=tanggal_selesai,
                is_active=is_active
            )
            log_audit(request.user, 'CREATE', 'TahunAjaran', ta.id, f"Menambahkan Tahun Ajaran {ta.nama} {ta.semester}", request)
            messages.success(request, f"Tahun Ajaran {ta.nama} ({ta.get_semester_display()}) berhasil ditambahkan.")
            return redirect('tahun_ajaran_list')

    daftar_ta = TahunAjaran.objects.all()
    return render(request, 'master_data/tahun_ajaran_list.html', {'daftar_ta': daftar_ta})


@admin_required
def tahun_ajaran_toggle(request, ta_id):
    ta = get_object_or_404(TahunAjaran, id=ta_id)
    ta.is_active = True
    ta.save()
    log_audit(request.user, 'ACTIVATE', 'TahunAjaran', ta.id, f"Mengaktifkan Tahun Ajaran {ta.nama} {ta.semester}", request)
    messages.success(request, f"Tahun Ajaran {ta.nama} ({ta.get_semester_display()}) kini menjadi Tahun Ajaran AKTIF.")
    return redirect('tahun_ajaran_list')


@admin_required
def tahun_ajaran_delete(request, ta_id):
    ta = get_object_or_404(TahunAjaran, id=ta_id)
    if ta.daftar_kelas.exists():
        messages.error(request, "Tahun ajaran tidak dapat dihapus karena masih memiliki relasi data kelas.")
        return redirect('tahun_ajaran_list')
    nama = str(ta)
    ta.delete()
    log_audit(request.user, 'DELETE', 'TahunAjaran', ta_id, f"Menghapus Tahun Ajaran {nama}", request)
    messages.success(request, f"Tahun Ajaran {nama} berhasil dihapus.")
    return redirect('tahun_ajaran_list')


# --- KELAS ---
@admin_required
def kelas_list(request):
    search = request.GET.get('q', '').strip()
    ta_filter = request.GET.get('ta', '')

    kelas_qs = Kelas.objects.select_related('tahun_ajaran', 'wali_kelas').all()
    if search:
        kelas_qs = kelas_qs.filter(
            Q(nama_kelas__icontains=search) |
            Q(tingkat__icontains=search) |
            Q(wali_kelas__username__icontains=search)
        )
    if ta_filter:
        kelas_qs = kelas_qs.filter(tahun_ajaran_id=ta_filter)

    daftar_ta = TahunAjaran.objects.all()
    daftar_wali = User.objects.filter(role__in=['ADMIN', 'PENGURUS'], is_active=True)

    paginator = Paginator(kelas_qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'master_data/kelas_list.html', {
        'page_obj': page_obj,
        'search': search,
        'ta_filter': ta_filter,
        'daftar_ta': daftar_ta,
        'daftar_wali': daftar_wali,
    })


@admin_required
def kelas_add(request):
    if request.method == 'POST':
        nama_kelas = request.POST.get('nama_kelas', '').strip()
        tingkat = request.POST.get('tingkat', '').strip()
        tahun_ajaran_id = request.POST.get('tahun_ajaran')
        wali_kelas_id = request.POST.get('wali_kelas')

        if not nama_kelas or not tingkat or not tahun_ajaran_id:
            messages.error(request, "Nama kelas, tingkat, dan tahun ajaran wajib diisi.")
            return redirect('kelas_list')

        ta = get_object_or_404(TahunAjaran, id=tahun_ajaran_id)
        wali = User.objects.filter(id=wali_kelas_id).first() if wali_kelas_id else None

        k = Kelas.objects.create(
            nama_kelas=nama_kelas,
            tingkat=tingkat,
            tahun_ajaran=ta,
            wali_kelas=wali,
            status=True
        )
        log_audit(request.user, 'CREATE', 'Kelas', k.id, f"Menambahkan Kelas {k.nama_kelas}", request)
        messages.success(request, f"Kelas {k.nama_kelas} berhasil ditambahkan.")
    return redirect('kelas_list')


@admin_required
def kelas_delete(request, kelas_id):
    k = get_object_or_404(Kelas, id=kelas_id)
    if k.santri_set.exists():
        messages.error(request, f"Kelas {k.nama_kelas} tidak dapat dihapus karena masih menampung data santri.")
        return redirect('kelas_list')
    nama = k.nama_kelas
    k.delete()
    log_audit(request.user, 'DELETE', 'Kelas', kelas_id, f"Menghapus Kelas {nama}", request)
    messages.success(request, f"Kelas {nama} berhasil dihapus.")
    return redirect('kelas_list')


# --- KAMAR ---
@admin_required
def kamar_list(request):
    search = request.GET.get('q', '').strip()
    gedung_filter = request.GET.get('gedung', '')

    kamar_qs = Kamar.objects.select_related('pengurus_kamar').all()
    if search:
        kamar_qs = kamar_qs.filter(
            Q(nama_kamar__icontains=search) |
            Q(gedung__icontains=search) |
            Q(pengurus_kamar__username__icontains=search)
        )
    if gedung_filter:
        kamar_qs = kamar_qs.filter(gedung=gedung_filter)

    daftar_gedung = Kamar.objects.values_list('gedung', flat=True).distinct()
    daftar_pengurus = User.objects.filter(role__in=['ADMIN', 'PENGURUS'], is_active=True)

    paginator = Paginator(kamar_qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'master_data/kamar_list.html', {
        'page_obj': page_obj,
        'search': search,
        'gedung_filter': gedung_filter,
        'daftar_gedung': daftar_gedung,
        'daftar_pengurus': daftar_pengurus,
    })


@admin_required
def kamar_add(request):
    if request.method == 'POST':
        nama_kamar = request.POST.get('nama_kamar', '').strip()
        gedung = request.POST.get('gedung', '').strip()
        kapasitas = int(request.POST.get('kapasitas', 20))
        pengurus_id = request.POST.get('pengurus_kamar')

        if not nama_kamar or not gedung:
            messages.error(request, "Nama kamar dan nama gedung/asrama wajib diisi.")
            return redirect('kamar_list')

        pengurus = User.objects.filter(id=pengurus_id).first() if pengurus_id else None

        k = Kamar.objects.create(
            nama_kamar=nama_kamar,
            gedung=gedung,
            kapasitas=kapasitas,
            pengurus_kamar=pengurus,
            status=True
        )
        log_audit(request.user, 'CREATE', 'Kamar', k.id, f"Menambahkan Kamar {k.nama_kamar} di {k.gedung}", request)
        messages.success(request, f"Kamar {k.nama_kamar} ({k.gedung}) berhasil ditambahkan.")
    return redirect('kamar_list')


@admin_required
def kamar_delete(request, kamar_id):
    k = get_object_or_404(Kamar, id=kamar_id)
    if k.santri_set.exists():
        messages.error(request, f"Kamar {k.nama_kamar} tidak dapat dihapus karena masih dihuni oleh santri.")
        return redirect('kamar_list')
    nama = k.nama_kamar
    k.delete()
    log_audit(request.user, 'DELETE', 'Kamar', kamar_id, f"Menghapus Kamar {nama}", request)
    messages.success(request, f"Kamar {nama} berhasil dihapus.")
    return redirect('kamar_list')
