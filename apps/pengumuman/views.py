from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q
from apps.accounts.decorators import admin_required, log_audit
from apps.pengumuman.models import KategoriPengumuman, Pengumuman
from apps.master_data.models import Kelas, Kamar


@admin_required
def admin_pengumuman_list(request):
    q = request.GET.get('q', '').strip()
    visibilitas = request.GET.get('visibilitas', '')
    qs = Pengumuman.objects.select_related('kategori', 'penulis').all()
    if q:
        qs = qs.filter(Q(judul__icontains=q) | Q(ringkasan__icontains=q))
    if visibilitas:
        qs = qs.filter(tipe_visibilitas=visibilitas)
    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'pengumuman/admin_list.html', {
        'page_obj': page_obj,
        'search': q,
        'visibilitas': visibilitas,
    })


@admin_required
def pengumuman_add(request):
    if request.method == 'POST':
        judul = request.POST.get('judul', '').strip()
        kategori_id = request.POST.get('kategori')
        ringkasan = request.POST.get('ringkasan', '').strip()
        isi = request.POST.get('isi', '').strip()
        tipe_visibilitas = request.POST.get('tipe_visibilitas', 'PUBLIK')
        target_role = request.POST.get('target_role', 'SEMUA')
        status = request.POST.get('status', 'DIPUBLIKASIKAN')
        is_penting = request.POST.get('is_penting') == 'on'

        if not judul or not kategori_id:
            messages.error(request, 'Judul dan kategori wajib diisi.')
        else:
            kategori = get_object_or_404(KategoriPengumuman, pk=kategori_id)
            p = Pengumuman.objects.create(
                judul=judul,
                kategori=kategori,
                ringkasan=ringkasan,
                isi=isi,
                tipe_visibilitas=tipe_visibilitas,
                target_role=target_role,
                status=status,
                is_penting=is_penting,
                penulis=request.user,
                poster=request.FILES.get('poster')
            )
            log_audit(request.user, 'CREATE', 'Pengumuman', p.id, f'Membuat pengumuman "{judul}"', request)
            messages.success(request, 'Pengumuman berhasil disimpan.')
            return redirect('admin_pengumuman_list')

    return render(request, 'pengumuman/pengumuman_form.html', {
        'action': 'Tambah',
        'kategori_all': KategoriPengumuman.objects.all(),
        'visibilitas_choices': Pengumuman.VISIBILITAS_CHOICES,
        'target_role_choices': Pengumuman.TARGET_ROLE_CHOICES,
        'status_choices': Pengumuman.STATUS_CHOICES,
    })


@admin_required
def pengumuman_edit(request, pk):
    p = get_object_or_404(Pengumuman, pk=pk)
    if request.method == 'POST':
        p.judul = request.POST.get('judul', '').strip()
        p.kategori = get_object_or_404(KategoriPengumuman, pk=request.POST.get('kategori'))
        p.ringkasan = request.POST.get('ringkasan', '').strip()
        p.isi = request.POST.get('isi', '').strip()
        p.tipe_visibilitas = request.POST.get('tipe_visibilitas', 'PUBLIK')
        p.target_role = request.POST.get('target_role', 'SEMUA')
        p.status = request.POST.get('status', 'DIPUBLIKASIKAN')
        p.is_penting = request.POST.get('is_penting') == 'on'
        if 'poster' in request.FILES:
            p.poster = request.FILES['poster']
        p.save()
        log_audit(request.user, 'UPDATE', 'Pengumuman', p.id, f'Memperbarui pengumuman "{p.judul}"', request)
        messages.success(request, 'Pengumuman berhasil diperbarui.')
        return redirect('admin_pengumuman_list')

    return render(request, 'pengumuman/pengumuman_form.html', {
        'action': 'Edit',
        'pengumuman': p,
        'kategori_all': KategoriPengumuman.objects.all(),
        'visibilitas_choices': Pengumuman.VISIBILITAS_CHOICES,
        'target_role_choices': Pengumuman.TARGET_ROLE_CHOICES,
        'status_choices': Pengumuman.STATUS_CHOICES,
    })


@admin_required
def pengumuman_delete(request, pk):
    p = get_object_or_404(Pengumuman, pk=pk)
    if request.method == 'POST':
        judul = p.judul
        p.delete()
        log_audit(request.user, 'DELETE', 'Pengumuman', pk, f'Menghapus pengumuman "{judul}"', request)
        messages.success(request, f'Pengumuman "{judul}" berhasil dihapus.')
    return redirect('admin_pengumuman_list')


@admin_required
def kategori_pengumuman_list(request):
    if request.method == 'POST':
        nama = request.POST.get('nama', '').strip()
        deskripsi = request.POST.get('deskripsi', '').strip()
        if nama:
            KategoriPengumuman.objects.get_or_create(nama=nama, defaults={'deskripsi': deskripsi})
            messages.success(request, f'Kategori "{nama}" berhasil ditambahkan.')
            return redirect('kategori_pengumuman_list')
    kategori_all = KategoriPengumuman.objects.all()
    return render(request, 'pengumuman/kategori_list.html', {'kategori_all': kategori_all})


@login_required
def internal_pengumuman_list(request):
    now = timezone.now()
    qs = Pengumuman.objects.filter(
        status='DIPUBLIKASIKAN',
        tanggal_publikasi__lte=now
    ).filter(
        Q(tanggal_berakhir__isnull=True) | Q(tanggal_berakhir__gte=now)
    ).select_related('kategori', 'penulis')

    # Filter internal announcements by user role
    if request.user.role != 'ADMIN' and not request.user.is_superuser:
        qs = qs.filter(Q(tipe_visibilitas='PUBLIK') | Q(target_role='SEMUA') | Q(target_role=request.user.role))

    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'pengumuman/internal_list.html', {'page_obj': page_obj})
