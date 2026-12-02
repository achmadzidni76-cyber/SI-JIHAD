from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from apps.accounts.decorators import admin_required, log_audit
from apps.accounts.models import User
from apps.master_data.models import Kamar, Kelas
from apps.pengurus.models import Pengurus

@admin_required
def pengurus_list(request):
    search = request.GET.get('q', '').strip()
    tipe_filter = request.GET.get('tipe', '')

    pengurus_qs = Pengurus.objects.select_related('user').prefetch_related('kamar_binaan', 'kelas_binaan').all()

    if search:
        pengurus_qs = pengurus_qs.filter(
            Q(nama__icontains=search) |
            Q(id_pengurus__icontains=search) |
            Q(jabatan__icontains=search) |
            Q(nomor_telepon__icontains=search)
        )

    if tipe_filter:
        pengurus_qs = pengurus_qs.filter(tipe_pengurus=tipe_filter)

    paginator = Paginator(pengurus_qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'pengurus/pengurus_list.html', {
        'page_obj': page_obj,
        'search': search,
        'tipe_filter': tipe_filter,
        'tipe_choices': Pengurus.TIPE_CHOICES,
    })


@admin_required
def pengurus_add(request):
    if request.method == 'POST':
        id_pengurus = request.POST.get('id_pengurus', '').strip()
        nama = request.POST.get('nama', '').strip()
        jabatan = request.POST.get('jabatan', '').strip()
        tipe_pengurus = request.POST.get('tipe_pengurus', 'PUSAT')
        nomor_telepon = request.POST.get('nomor_telepon', '').strip()
        kamar_ids = request.POST.getlist('kamar_binaan')
        kelas_ids = request.POST.getlist('kelas_binaan')

        if not id_pengurus or not nama or not jabatan:
            messages.error(request, "ID Pengurus, Nama, dan Jabatan wajib diisi.")
            return redirect('pengurus_add')

        if Pengurus.objects.filter(id_pengurus=id_pengurus).exists():
            messages.error(request, f"Pengurus dengan ID {id_pengurus} sudah terdaftar.")
            return redirect('pengurus_add')

        username = id_pengurus.lower().replace(' ', '')
        if User.objects.filter(username=username).exists():
            user = User.objects.get(username=username)
        else:
            user = User.objects.create_user(
                username=username,
                password='pengurus123',
                role='PENGURUS',
                first_name=nama,
                phone_number=nomor_telepon
            )

        pengurus = Pengurus.objects.create(
            user=user,
            id_pengurus=id_pengurus,
            nama=nama,
            jabatan=jabatan,
            tipe_pengurus=tipe_pengurus,
            nomor_telepon=nomor_telepon,
            status=True
        )

        if 'foto' in request.FILES:
            from config.storage import process_uploaded_image
            try:
                pengurus.foto = process_uploaded_image(
                    request.FILES['foto'],
                    prefix=f"pengurus_{pengurus.id}",
                    max_size=(512, 512),
                    square=True,
                )
                pengurus.save(update_fields=['foto'])
            except ValueError as exc:
                messages.warning(request, f"Data pengurus tersimpan, namun foto dilewati: {exc}")

        if kamar_ids:
            pengurus.kamar_binaan.set(kamar_ids)
        if kelas_ids:
            pengurus.kelas_binaan.set(kelas_ids)

        log_audit(request.user, 'CREATE', 'Pengurus', pengurus.id, f"Menambahkan pengurus {pengurus.nama} ({pengurus.jabatan})", request)
        messages.success(request, f"Pengurus {pengurus.nama} berhasil didaftarkan. Akun login dibuat: username={username}, password=pengurus123")
        return redirect('pengurus_list')

    daftar_kamar = Kamar.objects.filter(status=True)
    daftar_kelas = Kelas.objects.filter(status=True)

    return render(request, 'pengurus/pengurus_form.html', {
        'action': 'Tambah',
        'daftar_kamar': daftar_kamar,
        'daftar_kelas': daftar_kelas,
        'tipe_choices': Pengurus.TIPE_CHOICES,
    })


@admin_required
def pengurus_edit(request, pengurus_id):
    pengurus = get_object_or_404(Pengurus, id=pengurus_id)

    if request.method == 'POST':
        nama = request.POST.get('nama', '').strip()
        jabatan = request.POST.get('jabatan', '').strip()
        tipe_pengurus = request.POST.get('tipe_pengurus', 'PUSAT')
        nomor_telepon = request.POST.get('nomor_telepon', '').strip()
        kamar_ids = request.POST.getlist('kamar_binaan')
        kelas_ids = request.POST.getlist('kelas_binaan')

        pengurus.nama = nama
        pengurus.jabatan = jabatan
        pengurus.tipe_pengurus = tipe_pengurus
        pengurus.nomor_telepon = nomor_telepon

        if 'foto' in request.FILES:
            from config.storage import process_uploaded_image
            try:
                old_foto_name = pengurus.foto.name if pengurus.foto else ''
                pengurus.foto = process_uploaded_image(
                    request.FILES['foto'],
                    prefix=f"pengurus_{pengurus.id}",
                    max_size=(512, 512),
                    square=True,
                )
                if old_foto_name:
                    pengurus.foto.storage.delete(old_foto_name)
            except ValueError as exc:
                messages.warning(request, f"Foto tidak diperbarui: {exc}")

        pengurus.save()
        pengurus.kamar_binaan.set(kamar_ids)
        pengurus.kelas_binaan.set(kelas_ids)

        if pengurus.user:
            pengurus.user.first_name = nama
            pengurus.user.phone_number = nomor_telepon
            pengurus.user.save(update_fields=['first_name', 'phone_number'])

        log_audit(request.user, 'UPDATE', 'Pengurus', pengurus.id, f"Memperbarui data pengurus {pengurus.nama}", request)
        messages.success(request, f"Data pengurus {pengurus.nama} berhasil diperbarui.")
        return redirect('pengurus_list')

    daftar_kamar = Kamar.objects.filter(status=True)
    daftar_kelas = Kelas.objects.filter(status=True)

    return render(request, 'pengurus/pengurus_form.html', {
        'action': 'Edit',
        'pengurus': pengurus,
        'daftar_kamar': daftar_kamar,
        'daftar_kelas': daftar_kelas,
        'tipe_choices': Pengurus.TIPE_CHOICES,
    })


@admin_required
def pengurus_toggle_status(request, pengurus_id):
    pengurus = get_object_or_404(Pengurus, id=pengurus_id)
    pengurus.status = not pengurus.status
    pengurus.save()
    if pengurus.user:
        pengurus.user.is_active = pengurus.status
        pengurus.user.save(update_fields=['is_active'])
    log_audit(request.user, 'TOGGLE_STATUS', 'Pengurus', pengurus.id, f"Status pengurus {pengurus.nama} diubah", request)
    messages.success(request, f"Status pengurus {pengurus.nama} berhasil diubah.")
    return redirect('pengurus_list')


from apps.accounts.decorators import pengurus_required
from apps.kegiatan.models import JadwalKegiatan
from apps.santri.models import Santri


@pengurus_required
def pengurus_jadwal(request):
    jadwal_list = JadwalKegiatan.objects.select_related('kegiatan', 'kegiatan__kategori').filter(is_active=True, kegiatan__status=True)
    return render(request, 'pengurus/pengurus_jadwal.html', {'jadwal_list': jadwal_list})


@pengurus_required
def pengurus_santri_list(request):
    pengurus = getattr(request.user, 'pengurus_profile', None)
    q = request.GET.get('q', '').strip()
    qs = Santri.objects.select_related('kelas', 'kamar').filter(status='AKTIF')
    if pengurus and not request.user.is_superuser:
        if pengurus.tipe_pengurus == 'KAMAR' and pengurus.kamar_binaan.exists():
            qs = qs.filter(kamar__in=pengurus.kamar_binaan.all())
        elif pengurus.tipe_pengurus == 'KELAS' and pengurus.kelas_binaan.exists():
            qs = qs.filter(kelas__in=pengurus.kelas_binaan.all())
    if q:
        qs = qs.filter(Q(nama_lengkap__icontains=q) | Q(nis__icontains=q))
    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'pengurus/pengurus_santri_list.html', {'page_obj': page_obj, 'search': q, 'pengurus': pengurus})
