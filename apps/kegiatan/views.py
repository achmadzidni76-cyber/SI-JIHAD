from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
import json
from apps.accounts.decorators import admin_required, log_audit
from apps.kegiatan.models import KategoriKegiatan, Kegiatan, JadwalKegiatan


@admin_required
def kategori_kegiatan_list(request):
    q = request.GET.get('q', '')
    qs = KategoriKegiatan.objects.all()
    if q:
        qs = qs.filter(nama__icontains=q)
    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'kegiatan/kategori_kegiatan_list.html', {'page_obj': page_obj, 'search': q})


@admin_required
def kategori_kegiatan_add(request):
    if request.method == 'POST':
        nama = request.POST.get('nama', '').strip()
        deskripsi = request.POST.get('deskripsi', '').strip()
        warna = request.POST.get('warna_label', '#176B45').strip()
        if nama:
            if KategoriKegiatan.objects.filter(nama=nama).exists():
                messages.error(request, 'Kategori dengan nama tersebut sudah ada.')
            else:
                KategoriKegiatan.objects.create(nama=nama, deskripsi=deskripsi, warna_label=warna)
                log_audit(request.user, 'CREATE', 'KategoriKegiatan', details=f'Menambahkan kategori {nama}', request=request)
                messages.success(request, f'Kategori "{nama}" berhasil ditambahkan.')
                return redirect('kategori_kegiatan_list')
    return render(request, 'kegiatan/kategori_kegiatan_form.html', {'action': 'Tambah'})


@admin_required
def kategori_kegiatan_edit(request, pk):
    kategori = get_object_or_404(KategoriKegiatan, pk=pk)
    if request.method == 'POST':
        kategori.nama = request.POST.get('nama', '').strip()
        kategori.deskripsi = request.POST.get('deskripsi', '').strip()
        kategori.warna_label = request.POST.get('warna_label', '#176B45').strip()
        if kategori.nama:
            kategori.save()
            log_audit(request.user, 'UPDATE', 'KategoriKegiatan', kategori.id, f'Memperbarui kategori {kategori.nama}', request)
            messages.success(request, 'Kategori berhasil diperbarui.')
            return redirect('kategori_kegiatan_list')
        else:
            messages.error(request, 'Nama kategori tidak boleh kosong.')
    return render(request, 'kegiatan/kategori_kegiatan_form.html', {'action': 'Edit', 'kategori': kategori})


@login_required
def kegiatan_list(request):
    q = request.GET.get('q', '')
    kategori_filter = request.GET.get('kategori', '')
    qs = Kegiatan.objects.select_related('kategori').all()
    if q:
        qs = qs.filter(Q(nama__icontains=q) | Q(deskripsi__icontains=q))
    if kategori_filter:
        qs = qs.filter(kategori_id=kategori_filter)
    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    kategori_all = KategoriKegiatan.objects.all()
    return render(request, 'kegiatan/kegiatan_list.html', {
        'page_obj': page_obj, 'search': q,
        'kategori_all': kategori_all, 'kategori_filter': kategori_filter
    })


@admin_required
def kegiatan_add(request):
    if request.method == 'POST':
        nama = request.POST.get('nama', '').strip()
        deskripsi = request.POST.get('deskripsi', '').strip()
        kategori_id = request.POST.get('kategori')
        target_peserta = request.POST.get('target_peserta', 'SEMUA')
        kelas_ids = request.POST.getlist('kelas_wajib')
        kamar_ids = request.POST.getlist('kamar_wajib')

        if not nama or not kategori_id:
            messages.error(request, 'Nama kegiatan dan kategori wajib diisi.')
            return redirect('kegiatan_add')

        kategori = get_object_or_404(KategoriKegiatan, pk=kategori_id)
        kegiatan = Kegiatan.objects.create(
            nama=nama, deskripsi=deskripsi, kategori=kategori,
            target_peserta=target_peserta, status=True
        )
        if kelas_ids:
            kegiatan.kelas_wajib.set(kelas_ids)
        if kamar_ids:
            kegiatan.kamar_wajib.set(kamar_ids)
        log_audit(request.user, 'CREATE', 'Kegiatan', kegiatan.id, f'Menambahkan kegiatan {nama}', request)
        messages.success(request, f'Kegiatan "{nama}" berhasil ditambahkan.')
        return redirect('kegiatan_list')

    kategori_all = KategoriKegiatan.objects.all()
    from apps.master_data.models import Kelas, Kamar
    daftar_kelas = Kelas.objects.filter(status=True)
    daftar_kamar = Kamar.objects.filter(status=True)
    return render(request, 'kegiatan/kegiatan_form.html', {
        'action': 'Tambah', 'kategori_all': kategori_all,
        'daftar_kelas': daftar_kelas, 'daftar_kamar': daftar_kamar,
        'target_choices': Kegiatan.TARGET_CHOICES,
    })


@admin_required
def kegiatan_edit(request, pk):
    kegiatan = get_object_or_404(Kegiatan, pk=pk)
    if request.method == 'POST':
        kegiatan.nama = request.POST.get('nama', '').strip()
        kegiatan.deskripsi = request.POST.get('deskripsi', '').strip()
        kategori_id = request.POST.get('kategori')
        kegiatan.target_peserta = request.POST.get('target_peserta', 'SEMUA')
        kegiatan.status = request.POST.get('status') == 'on'
        kegiatan.kategori = get_object_or_404(KategoriKegiatan, pk=kategori_id) if kategori_id else kegiatan.kategori
        kegiatan.save()
        kegiatan.kelas_wajib.set(request.POST.getlist('kelas_wajib'))
        kegiatan.kamar_wajib.set(request.POST.getlist('kamar_wajib'))
        log_audit(request.user, 'UPDATE', 'Kegiatan', kegiatan.id, f'Memperbarui kegiatan {kegiatan.nama}', request)
        messages.success(request, 'Kegiatan berhasil diperbarui.')
        return redirect('kegiatan_list')

    kategori_all = KategoriKegiatan.objects.all()
    from apps.master_data.models import Kelas, Kamar
    daftar_kelas = Kelas.objects.filter(status=True)
    daftar_kamar = Kamar.objects.filter(status=True)
    return render(request, 'kegiatan/kegiatan_form.html', {
        'action': 'Edit', 'kegiatan': kegiatan, 'kategori_all': kategori_all,
        'daftar_kelas': daftar_kelas, 'daftar_kamar': daftar_kamar,
        'target_choices': Kegiatan.TARGET_CHOICES,
    })


@login_required
def kegiatan_detail(request, pk):
    kegiatan = get_object_or_404(Kegiatan, pk=pk)
    jadwal_list = kegiatan.daftar_jadwal.all()
    return render(request, 'kegiatan/kegiatan_detail.html', {'kegiatan': kegiatan, 'jadwal_list': jadwal_list})


@login_required
def jadwal_list(request):
    q = request.GET.get('q', '')
    kegiatan_filter = request.GET.get('kegiatan', '')
    qs = JadwalKegiatan.objects.select_related('kegiatan', 'kegiatan__kategori').filter(kegiatan__status=True)
    if q:
        qs = qs.filter(kegiatan__nama__icontains=q)
    if kegiatan_filter:
        qs = qs.filter(kegiatan_id=kegiatan_filter)
    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    kegiatan_all = Kegiatan.objects.filter(status=True)
    return render(request, 'kegiatan/jadwal_list.html', {
        'page_obj': page_obj, 'search': q,
        'kegiatan_all': kegiatan_all, 'kegiatan_filter': kegiatan_filter
    })


@admin_required
def jadwal_add(request):
    if request.method == 'POST':
        kegiatan_id = request.POST.get('kegiatan')
        tipe_pengulangan = request.POST.get('tipe_pengulangan', 'HARIAN')
        hari = request.POST.get('hari') or None
        tanggal_spesifik = request.POST.get('tanggal_spesifik') or None
        jam_mulai = request.POST.get('jam_mulai')
        jam_selesai = request.POST.get('jam_selesai')
        jam_buka_presensi = request.POST.get('jam_buka_presensi')
        batas_tepat_waktu = request.POST.get('batas_tepat_waktu')
        jam_tutup_presensi = request.POST.get('jam_tutup_presensi')

        if not kegiatan_id or not jam_mulai:
            messages.error(request, 'Kegiatan dan jam mulai wajib diisi.')
        else:
            kegiatan = get_object_or_404(Kegiatan, pk=kegiatan_id)
            JadwalKegiatan.objects.create(
                kegiatan=kegiatan, tipe_pengulangan=tipe_pengulangan,
                hari=int(hari) if hari else None,
                tanggal_spesifik=tanggal_spesifik,
                jam_mulai=jam_mulai, jam_selesai=jam_selesai,
                jam_buka_presensi=jam_buka_presensi or jam_mulai,
                batas_tepat_waktu=batas_tepat_waktu or jam_mulai,
                jam_tutup_presensi=jam_tutup_presensi or jam_selesai
            )
            log_audit(request.user, 'CREATE', 'JadwalKegiatan', details=f'Menambahkan jadwal {kegiatan.nama}', request=request)
            messages.success(request, 'Jadwal berhasil ditambahkan.')
            return redirect('jadwal_list')

    kegiatan_all = Kegiatan.objects.filter(status=True)
    hari_choices = JadwalKegiatan.HARI_CHOICES
    pengulangan_choices = JadwalKegiatan.PENGULANGAN_CHOICES
    return render(request, 'kegiatan/jadwal_form.html', {
        'action': 'Tambah', 'kegiatan_all': kegiatan_all,
        'hari_choices': hari_choices, 'pengulangan_choices': pengulangan_choices
    })


@admin_required
def jadwal_edit(request, pk):
    jadwal = get_object_or_404(JadwalKegiatan, pk=pk)
    if request.method == 'POST':
        jadwal.kegiatan = get_object_or_404(Kegiatan, pk=request.POST.get('kegiatan'))
        jadwal.tipe_pengulangan = request.POST.get('tipe_pengulangan', 'HARIAN')
        hari = request.POST.get('hari')
        jadwal.hari = int(hari) if hari else None
        jadwal.tanggal_spesifik = request.POST.get('tanggal_spesifik') or None
        jadwal.jam_mulai = request.POST.get('jam_mulai')
        jadwal.jam_selesai = request.POST.get('jam_selesai')
        jadwal.jam_buka_presensi = request.POST.get('jam_buka_presensi')
        jadwal.batas_tepat_waktu = request.POST.get('batas_tepat_waktu')
        jadwal.jam_tutup_presensi = request.POST.get('jam_tutup_presensi')
        jadwal.is_active = request.POST.get('is_active') == 'on'
        jadwal.save()
        log_audit(request.user, 'UPDATE', 'JadwalKegiatan', jadwal.id, f'Memperbarui jadwal {jadwal.kegiatan.nama}', request)
        messages.success(request, 'Jadwal berhasil diperbarui.')
        return redirect('jadwal_list')

    kegiatan_all = Kegiatan.objects.filter(status=True)
    hari_choices = JadwalKegiatan.HARI_CHOICES
    pengulangan_choices = JadwalKegiatan.PENGULANGAN_CHOICES
    return render(request, 'kegiatan/jadwal_form.html', {
        'action': 'Edit', 'jadwal': jadwal, 'kegiatan_all': kegiatan_all,
        'hari_choices': hari_choices, 'pengulangan_choices': pengulangan_choices
    })


@login_required
def kalender_kegiatan(request):
    jadwal_all = JadwalKegiatan.objects.select_related('kegiatan', 'kegiatan__kategori').filter(kegiatan__status=True, is_active=True)
    events = []
    for jadwal in jadwal_all:
        event = {
            'title': jadwal.kegiatan.nama,
            'startTime': str(jadwal.jam_mulai),
            'endTime': str(jadwal.jam_selesai) if jadwal.jam_selesai else None,
            'backgroundColor': jadwal.kegiatan.kategori.warna_label if jadwal.kegiatan.kategori else '#176B45',
            'borderColor': 'transparent',
            'extendedProps': {'kegiatan': jadwal.kegiatan.nama, 'tipe': jadwal.tipe_pengulangan}
        }
        if jadwal.tipe_pengulangan == 'HARIAN':
            event['daysOfWeek'] = [0, 1, 2, 3, 4, 5, 6]
        elif jadwal.tipe_pengulangan == 'MINGGUAN' and jadwal.hari is not None:
            # Django: 0=Senin, FullCalendar: 0=Minggu. So we add 1 mod 7
            event['daysOfWeek'] = [(jadwal.hari + 1) % 7]
        elif jadwal.tipe_pengulangan == 'SEKALI' and jadwal.tanggal_spesifik:
            event['start'] = str(jadwal.tanggal_spesifik) + 'T' + str(jadwal.jam_mulai)
            if jadwal.jam_selesai:
                event['end'] = str(jadwal.tanggal_spesifik) + 'T' + str(jadwal.jam_selesai)
        events.append(event)
    return render(request, 'kegiatan/kalender.html', {'events_json': json.dumps(events)})
