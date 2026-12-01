from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from apps.accounts.decorators import admin_required, log_audit
from apps.accounts.models import User
from apps.santri.models import Santri
from apps.orang_tua.models import OrangTua, SantriOrangTua

@admin_required
def orang_tua_list(request):
    search = request.GET.get('q', '').strip()
    status_filter = request.GET.get('verified', '')

    ot_qs = OrangTua.objects.select_related('user').prefetch_related('relasi_santri__santri').all()

    if search:
        ot_qs = ot_qs.filter(
            Q(nama__icontains=search) |
            Q(id_orang_tua__icontains=search) |
            Q(nomor_telepon__icontains=search) |
            Q(email__icontains=search)
        )

    if status_filter != '':
        ot_qs = ot_qs.filter(is_verified=(status_filter == '1'))

    paginator = Paginator(ot_qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'orang_tua/orang_tua_list.html', {
        'page_obj': page_obj,
        'search': search,
        'status_filter': status_filter,
    })


@admin_required
def orang_tua_add(request):
    if request.method == 'POST':
        id_orang_tua = request.POST.get('id_orang_tua', '').strip()
        nama = request.POST.get('nama', '').strip()
        nomor_telepon = request.POST.get('nomor_telepon', '').strip()
        email = request.POST.get('email', '').strip()
        alamat = request.POST.get('alamat', '').strip()
        pekerjaan = request.POST.get('pekerjaan', '').strip()
        santri_ids = request.POST.getlist('santri_anak')
        hubungan = request.POST.get('hubungan', 'AYAH')

        if not id_orang_tua or not nama or not nomor_telepon:
            messages.error(request, "ID Orang Tua, Nama, dan Nomor WhatsApp wajib diisi.")
            return redirect('orang_tua_add')

        if OrangTua.objects.filter(id_orang_tua=id_orang_tua).exists():
            messages.error(request, f"ID Orang Tua {id_orang_tua} sudah terdaftar.")
            return redirect('orang_tua_add')

        username = id_orang_tua.lower().replace(' ', '')
        if User.objects.filter(username=username).exists():
            user = User.objects.get(username=username)
        else:
            user = User.objects.create_user(
                username=username,
                password='orangtua123',
                role='ORANG_TUA',
                first_name=nama,
                email=email,
                phone_number=nomor_telepon
            )

        ot = OrangTua.objects.create(
            user=user,
            id_orang_tua=id_orang_tua,
            nama=nama,
            nomor_telepon=nomor_telepon,
            email=email,
            alamat=alamat,
            pekerjaan=pekerjaan,
            is_verified=True
        )

        for s_id in santri_ids:
            santri = Santri.objects.filter(id=s_id).first()
            if santri:
                SantriOrangTua.objects.get_or_create(
                    orang_tua=ot,
                    santri=santri,
                    defaults={'hubungan': hubungan, 'is_primary': True}
                )

        log_audit(request.user, 'CREATE', 'OrangTua', ot.id, f"Menambahkan data wali {ot.nama}", request)
        messages.success(request, f"Data Orang Tua {ot.nama} berhasil didaftarkan. Akun login dibuat: username={username}, password=orangtua123")
        return redirect('orang_tua_list')

    daftar_santri = Santri.objects.filter(status='AKTIF').order_by('nama_lengkap')
    return render(request, 'orang_tua/orang_tua_form.html', {
        'action': 'Tambah',
        'daftar_santri': daftar_santri,
        'hubungan_choices': SantriOrangTua.HUBUNGAN_CHOICES,
    })


@admin_required
def orang_tua_edit(request, ot_id):
    ot = get_object_or_404(OrangTua, id=ot_id)

    if request.method == 'POST':
        nama = request.POST.get('nama', '').strip()
        nomor_telepon = request.POST.get('nomor_telepon', '').strip()
        email = request.POST.get('email', '').strip()
        alamat = request.POST.get('alamat', '').strip()
        pekerjaan = request.POST.get('pekerjaan', '').strip()
        is_verified = request.POST.get('is_verified') == 'on'
        santri_ids = request.POST.getlist('santri_anak')
        hubungan = request.POST.get('hubungan', 'AYAH')

        ot.nama = nama
        ot.nomor_telepon = nomor_telepon
        ot.email = email
        ot.alamat = alamat
        ot.pekerjaan = pekerjaan
        ot.is_verified = is_verified
        ot.save()

        # Update linked children
        SantriOrangTua.objects.filter(orang_tua=ot).delete()
        for s_id in santri_ids:
            santri = Santri.objects.filter(id=s_id).first()
            if santri:
                SantriOrangTua.objects.create(
                    orang_tua=ot,
                    santri=santri,
                    hubungan=hubungan,
                    is_primary=True
                )

        if ot.user:
            ot.user.first_name = nama
            ot.user.email = email
            ot.user.phone_number = nomor_telepon
            ot.user.save(update_fields=['first_name', 'email', 'phone_number'])

        log_audit(request.user, 'UPDATE', 'OrangTua', ot.id, f"Memperbarui data wali {ot.nama}", request)
        messages.success(request, f"Data Orang Tua {ot.nama} berhasil diperbarui.")
        return redirect('orang_tua_list')

    daftar_santri = Santri.objects.filter(status='AKTIF').order_by('nama_lengkap')
    connected_santri_ids = list(ot.relasi_santri.values_list('santri_id', flat=True))

    return render(request, 'orang_tua/orang_tua_form.html', {
        'action': 'Edit',
        'ot': ot,
        'daftar_santri': daftar_santri,
        'connected_santri_ids': connected_santri_ids,
        'hubungan_choices': SantriOrangTua.HUBUNGAN_CHOICES,
    })


@admin_required
def orang_tua_toggle_verify(request, ot_id):
    ot = get_object_or_404(OrangTua, id=ot_id)
    ot.is_verified = not ot.is_verified
    ot.save(update_fields=['is_verified'])
    status_str = "Diverifikasi" if ot.is_verified else "Dibatalkan Verifikasi"
    log_audit(request.user, 'TOGGLE_VERIFY', 'OrangTua', ot.id, f"{status_str} wali {ot.nama}", request)
    messages.success(request, f"Status verifikasi {ot.nama} berhasil diubah: {status_str}.")
    return redirect('orang_tua_list')


from apps.accounts.decorators import orang_tua_required
from apps.presensi.models import Presensi
from apps.perizinan.models import Perizinan


@orang_tua_required
def orang_tua_monitoring(request):
    orang_tua = getattr(request.user, 'orang_tua_profile', None)
    if not orang_tua:
        return redirect('profile')
    daftar_relasi = SantriOrangTua.objects.filter(orang_tua=orang_tua).select_related('santri__kelas', 'santri__kamar')
    child_id = request.GET.get('santri_id')
    selected_santri = None
    if child_id:
        rel = daftar_relasi.filter(santri_id=child_id).first()
        if rel:
            selected_santri = rel.santri
    if not selected_santri and daftar_relasi.exists():
        selected_santri = daftar_relasi.first().santri

    presensi_list = Presensi.objects.filter(santri=selected_santri).select_related('sesi__kegiatan').order_by('-sesi__tanggal', '-waktu_presensi')[:30] if selected_santri else []
    return render(request, 'orang_tua/monitoring.html', {
        'daftar_relasi': daftar_relasi,
        'selected_santri': selected_santri,
        'presensi_list': presensi_list,
    })


@orang_tua_required
def orang_tua_riwayat(request):
    orang_tua = getattr(request.user, 'orang_tua_profile', None)
    if not orang_tua:
        return redirect('profile')
    daftar_relasi = SantriOrangTua.objects.filter(orang_tua=orang_tua).select_related('santri')
    child_id = request.GET.get('santri_id')
    selected_santri = None
    if child_id:
        rel = daftar_relasi.filter(santri_id=child_id).first()
        if rel:
            selected_santri = rel.santri
    if not selected_santri and daftar_relasi.exists():
        selected_santri = daftar_relasi.first().santri

    status_filter = request.GET.get('status', '')
    qs = Presensi.objects.filter(santri=selected_santri).select_related('sesi__kegiatan').order_by('-sesi__tanggal') if selected_santri else Presensi.objects.none()
    if status_filter:
        qs = qs.filter(status=status_filter)
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'orang_tua/riwayat.html', {
        'daftar_relasi': daftar_relasi,
        'selected_santri': selected_santri,
        'page_obj': page_obj,
        'status_filter': status_filter,
        'status_choices': Presensi.STATUS_CHOICES,
    })
