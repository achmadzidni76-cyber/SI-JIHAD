from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils import timezone
from django.db.models import Q
from apps.accounts.decorators import admin_required, pengurus_required, santri_required, orang_tua_required, log_audit
from apps.santri.models import Santri
from apps.orang_tua.models import SantriOrangTua
from apps.perizinan.models import Perizinan
from apps.presensi.models import Presensi
from apps.notifikasi.models import Notifikasi


@admin_required
def perizinan_admin_list(request):
    status_filter = request.GET.get('status', '')
    q = request.GET.get('q', '').strip()
    qs = Perizinan.objects.select_related('santri', 'diajukan_oleh', 'diverifikasi_oleh').all()
    if status_filter:
        qs = qs.filter(status=status_filter)
    if q:
        qs = qs.filter(Q(santri__nama_lengkap__icontains=q) | Q(santri__nis__icontains=q) | Q(alasan__icontains=q))
    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    santri_all = Santri.objects.filter(status='AKTIF')
    return render(request, 'perizinan/perizinan_list.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'search': q,
        'status_choices': Perizinan.STATUS_CHOICES,
        'jenis_choices': Perizinan.JENIS_CHOICES,
        'santri_all': santri_all,
    })


@pengurus_required
def pengurus_perizinan(request):
    status_filter = request.GET.get('status', '')
    q = request.GET.get('q', '').strip()
    qs = Perizinan.objects.select_related('santri', 'diajukan_oleh', 'diverifikasi_oleh').all()

    if request.user.role == 'PENGURUS' and not request.user.is_superuser:
        pengurus = getattr(request.user, 'pengurus_profile', None)
        if pengurus:
            if pengurus.tipe_pengurus == 'KAMAR' and pengurus.kamar_binaan.exists():
                qs = qs.filter(santri__kamar__in=pengurus.kamar_binaan.all())
            elif pengurus.tipe_pengurus == 'KELAS' and pengurus.kelas_binaan.exists():
                qs = qs.filter(santri__kelas__in=pengurus.kelas_binaan.all())

    if status_filter:
        qs = qs.filter(status=status_filter)
    if q:
        qs = qs.filter(Q(santri__nama_lengkap__icontains=q) | Q(santri__nis__icontains=q))
    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    santri_all = Santri.objects.filter(status='AKTIF')
    return render(request, 'perizinan/perizinan_list.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'search': q,
        'status_choices': Perizinan.STATUS_CHOICES,
        'jenis_choices': Perizinan.JENIS_CHOICES,
        'santri_all': santri_all,
    })


@pengurus_required
def perizinan_verifikasi(request, pk):
    izin = get_object_or_404(Perizinan, pk=pk)
    if request.method == 'POST':
        keputusan = request.POST.get('status')  # DISETUJUI or DITOLAK
        catatan = request.POST.get('catatan_petugas', '').strip()
        if keputusan in ['DISETUJUI', 'DITOLAK']:
            izin.status = keputusan
            izin.catatan_petugas = catatan
            izin.diverifikasi_oleh = request.user
            izin.diverifikasi_pada = timezone.now()
            izin.save()

            # If approved, update any open or BELUM_PRESENSI records in the date range
            if keputusan == 'DISETUJUI':
                new_presensi_status = 'SAKIT' if izin.jenis_izin == 'SAKIT' else 'IZIN'
                Presensi.objects.filter(
                    santri=izin.santri,
                    sesi__tanggal__gte=izin.tanggal_mulai,
                    sesi__tanggal__lte=izin.tanggal_selesai,
                    status='BELUM_PRESENSI'
                ).update(
                    status=new_presensi_status,
                    keterangan=f"Izin disetujui: {izin.alasan[:80]}"
                )

            # Notify submitter
            Notifikasi.objects.create(
                user=izin.diajukan_oleh,
                judul=f"Perizinan {izin.get_status_display()}: {izin.santri.nama_lengkap}",
                pesan=f"Pengajuan {izin.get_jenis_izin_display()} untuk {izin.santri.nama_lengkap} telah {izin.get_status_display()}. {catatan}",
                kategori='IZIN',
                tautan='/perizinan/santri/' if izin.diajukan_oleh.role == 'SANTRI' else '/perizinan/pengajuan-izin/'
            )

            log_audit(request.user, 'VERIFY_IZIN', 'Perizinan', izin.id, f"Izin #{izin.id} -> {keputusan}", request)
            messages.success(request, f"Perizinan {izin.santri.nama_lengkap} telah {izin.get_status_display()}.")

    if request.user.role == 'PENGURUS':
        return redirect('pengurus_perizinan')
    return redirect('perizinan_admin_list')


@pengurus_required
def perizinan_add(request):
    if request.method == 'POST':
        santri_id = request.POST.get('santri')
        jenis_izin = request.POST.get('jenis_izin', 'IZIN')
        tanggal_mulai = request.POST.get('tanggal_mulai')
        tanggal_selesai = request.POST.get('tanggal_selesai')
        alasan = request.POST.get('alasan', '').strip()
        santri = get_object_or_404(Santri, pk=santri_id)

        izin = Perizinan.objects.create(
            santri=santri,
            diajukan_oleh=request.user,
            jenis_izin=jenis_izin,
            tanggal_mulai=tanggal_mulai,
            tanggal_selesai=tanggal_selesai,
            alasan=alasan,
            status='DISETUJUI',
            diverifikasi_oleh=request.user,
            diverifikasi_pada=timezone.now(),
            dokumen_pendukung=request.FILES.get('dokumen_pendukung')
        )
        new_st = 'SAKIT' if jenis_izin == 'SAKIT' else 'IZIN'
        Presensi.objects.filter(
            santri=santri,
            sesi__tanggal__gte=tanggal_mulai,
            sesi__tanggal__lte=tanggal_selesai,
            status='BELUM_PRESENSI'
        ).update(status=new_st, keterangan=f"Input izin oleh petugas: {alasan[:80]}")

        messages.success(request, f"Data perizinan {santri.nama_lengkap} berhasil dicatat dan disetujui.")
    if request.user.role == 'PENGURUS':
        return redirect('pengurus_perizinan')
    return redirect('perizinan_admin_list')


@santri_required
def santri_perizinan(request):
    santri = getattr(request.user, 'santri_profile', None)
    if not santri:
        return redirect('profile')
    daftar_izin = Perizinan.objects.filter(santri=santri).order_by('-created_at')
    return render(request, 'perizinan/santri_perizinan.html', {'santri': santri, 'daftar_izin': daftar_izin})


@orang_tua_required
def orang_tua_pengajuan_izin(request):
    orang_tua = getattr(request.user, 'orang_tua_profile', None)
    if not orang_tua:
        return redirect('profile')
    anak_list = [rel.santri for rel in SantriOrangTua.objects.filter(orang_tua=orang_tua).select_related('santri')]

    if request.method == 'POST':
        santri_id = request.POST.get('santri')
        jenis_izin = request.POST.get('jenis_izin', 'IZIN')
        tanggal_mulai = request.POST.get('tanggal_mulai')
        tanggal_selesai = request.POST.get('tanggal_selesai')
        alasan = request.POST.get('alasan', '').strip()

        santri = get_object_or_404(Santri, pk=santri_id)
        if santri not in anak_list:
            messages.error(request, "Anda tidak memiliki akses untuk santri tersebut.")
            return redirect('orang_tua_pengajuan_izin')

        Perizinan.objects.create(
            santri=santri,
            diajukan_oleh=request.user,
            jenis_izin=jenis_izin,
            tanggal_mulai=tanggal_mulai,
            tanggal_selesai=tanggal_selesai,
            alasan=alasan,
            status='MENUNGGU',
            dokumen_pendukung=request.FILES.get('dokumen_pendukung')
        )
        messages.success(request, f"Pengajuan izin untuk {santri.nama_lengkap} berhasil dikirim dan menunggu verifikasi pengurus.")
        return redirect('orang_tua_pengajuan_izin')

    riwayat_izin = Perizinan.objects.filter(santri__in=anak_list).select_related('santri').order_by('-created_at')
    return render(request, 'perizinan/orang_tua_pengajuan.html', {
        'anak_list': anak_list,
        'riwayat_izin': riwayat_izin,
        'jenis_choices': Perizinan.JENIS_CHOICES,
    })
