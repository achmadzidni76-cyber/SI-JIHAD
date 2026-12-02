import io
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

from apps.accounts.decorators import admin_required, log_audit
from apps.accounts.models import User
from apps.master_data.models import Kelas, Kamar, TahunAjaran
from apps.santri.models import Santri, RiwayatKelas, RiwayatKamar

@admin_required
def santri_list(request):
    search = request.GET.get('q', '').strip()
    kelas_id = request.GET.get('kelas', '')
    kamar_id = request.GET.get('kamar', '')
    status_filter = request.GET.get('status', '')

    santri_qs = Santri.objects.select_related('kelas', 'kamar', 'user', 'tahun_ajaran').all()

    if search:
        santri_qs = santri_qs.filter(
            Q(nama_lengkap__icontains=search) |
            Q(nis__icontains=search) |
            Q(tempat_lahir__icontains=search) |
            Q(alamat__icontains=search)
        )

    if kelas_id:
        santri_qs = santri_qs.filter(kelas_id=kelas_id)

    if kamar_id:
        santri_qs = santri_qs.filter(kamar_id=kamar_id)

    if status_filter:
        santri_qs = santri_qs.filter(status=status_filter)

    daftar_kelas = Kelas.objects.filter(status=True)
    daftar_kamar = Kamar.objects.filter(status=True)

    paginator = Paginator(santri_qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'santri/santri_list.html', {
        'page_obj': page_obj,
        'search': search,
        'kelas_id': kelas_id,
        'kamar_id': kamar_id,
        'status_filter': status_filter,
        'daftar_kelas': daftar_kelas,
        'daftar_kamar': daftar_kamar,
        'status_choices': Santri.STATUS_CHOICES,
    })


@admin_required
def santri_add(request):
    if request.method == 'POST':
        nis = request.POST.get('nis', '').strip()
        nama_lengkap = request.POST.get('nama_lengkap', '').strip()
        tempat_lahir = request.POST.get('tempat_lahir', '').strip()
        tanggal_lahir = request.POST.get('tanggal_lahir')
        jenis_kelamin = request.POST.get('jenis_kelamin', 'L')
        alamat = request.POST.get('alamat', '').strip()
        nomor_telepon = request.POST.get('nomor_telepon', '').strip()
        tanggal_masuk = request.POST.get('tanggal_masuk') or timezone.localdate()
        kelas_id = request.POST.get('kelas')
        kamar_id = request.POST.get('kamar')
        tahun_ajaran_id = request.POST.get('tahun_ajaran')

        if not nis or not nama_lengkap or not tanggal_lahir:
            messages.error(request, "NIS, Nama Lengkap, dan Tanggal Lahir wajib diisi.")
            return redirect('santri_add')

        if Santri.objects.filter(nis=nis).exists():
            messages.error(request, f"Santri dengan NIS {nis} sudah terdaftar di sistem.")
            return redirect('santri_add')

        # Check or create User account for Santri
        username = nis
        if User.objects.filter(username=username).exists():
            user = User.objects.get(username=username)
        else:
            user = User.objects.create_user(
                username=username,
                password='santri123',
                role='SANTRI',
                first_name=nama_lengkap,
                phone_number=nomor_telepon
            )

        kelas = Kelas.objects.filter(id=kelas_id).first() if kelas_id else None
        kamar = Kamar.objects.filter(id=kamar_id).first() if kamar_id else None
        tahun_ajaran = TahunAjaran.objects.filter(id=tahun_ajaran_id).first() if tahun_ajaran_id else TahunAjaran.objects.filter(is_active=True).first()

        santri = Santri.objects.create(
            user=user,
            nis=nis,
            nama_lengkap=nama_lengkap,
            tempat_lahir=tempat_lahir,
            tanggal_lahir=tanggal_lahir,
            jenis_kelamin=jenis_kelamin,
            alamat=alamat,
            nomor_telepon=nomor_telepon,
            tanggal_masuk=tanggal_masuk,
            kelas=kelas,
            kamar=kamar,
            tahun_ajaran=tahun_ajaran,
            status='AKTIF'
        )

        if 'foto' in request.FILES:
            from config.storage import process_uploaded_image
            try:
                santri.foto = process_uploaded_image(
                    request.FILES['foto'],
                    prefix=f"santri_{santri.id}",
                    max_size=(600, 750),
                    square=False,
                )
                santri.save(update_fields=['foto'])
            except ValueError as exc:
                messages.warning(request, f"Data santri tersimpan, namun foto dilewati: {exc}")

        # Record initial class and room history
        if kelas and tahun_ajaran:
            RiwayatKelas.objects.create(santri=santri, kelas=kelas, tahun_ajaran=tahun_ajaran, keterangan="Penempatan Awal")
        if kamar:
            RiwayatKamar.objects.create(santri=santri, kamar=kamar, keterangan="Penempatan Awal")

        log_audit(request.user, 'CREATE', 'Santri', santri.id, f"Menambahkan santri baru {santri.nama_lengkap} (NIS: {santri.nis})", request)
        messages.success(request, f"Santri {santri.nama_lengkap} berhasil didaftarkan. Akun login dibuat: username={username}, password=santri123")
        return redirect('santri_detail', santri_id=santri.id)

    daftar_kelas = Kelas.objects.filter(status=True)
    daftar_kamar = Kamar.objects.filter(status=True)
    daftar_ta = TahunAjaran.objects.all()

    return render(request, 'santri/santri_form.html', {
        'action': 'Tambah',
        'daftar_kelas': daftar_kelas,
        'daftar_kamar': daftar_kamar,
        'daftar_ta': daftar_ta,
    })


@admin_required
def santri_edit(request, santri_id):
    santri = get_object_or_404(Santri, id=santri_id)

    if request.method == 'POST':
        nama_lengkap = request.POST.get('nama_lengkap', '').strip()
        tempat_lahir = request.POST.get('tempat_lahir', '').strip()
        tanggal_lahir = request.POST.get('tanggal_lahir')
        jenis_kelamin = request.POST.get('jenis_kelamin', 'L')
        alamat = request.POST.get('alamat', '').strip()
        nomor_telepon = request.POST.get('nomor_telepon', '').strip()
        status_santri = request.POST.get('status', 'AKTIF')
        kelas_id = request.POST.get('kelas')
        kamar_id = request.POST.get('kamar')
        tahun_ajaran_id = request.POST.get('tahun_ajaran')

        new_kelas = Kelas.objects.filter(id=kelas_id).first() if kelas_id else None
        new_kamar = Kamar.objects.filter(id=kamar_id).first() if kamar_id else None
        new_ta = TahunAjaran.objects.filter(id=tahun_ajaran_id).first() if tahun_ajaran_id else santri.tahun_ajaran

        # Check if class changed -> record history
        if new_kelas and new_kelas != santri.kelas:
            RiwayatKelas.objects.create(
                santri=santri,
                kelas=new_kelas,
                tahun_ajaran=new_ta or santri.tahun_ajaran,
                keterangan="Pindah / Kenaikan Kelas"
            )

        # Check if room changed -> record history
        if new_kamar and new_kamar != santri.kamar:
            RiwayatKamar.objects.create(
                santri=santri,
                kamar=new_kamar,
                keterangan="Pindah Kamar Asrama"
            )

        santri.nama_lengkap = nama_lengkap
        santri.tempat_lahir = tempat_lahir
        santri.tanggal_lahir = tanggal_lahir
        santri.jenis_kelamin = jenis_kelamin
        santri.alamat = alamat
        santri.nomor_telepon = nomor_telepon
        santri.status = status_santri
        santri.kelas = new_kelas
        santri.kamar = new_kamar
        santri.tahun_ajaran = new_ta

        if 'foto' in request.FILES:
            from config.storage import process_uploaded_image
            try:
                old_foto_name = santri.foto.name if santri.foto else ''
                santri.foto = process_uploaded_image(
                    request.FILES['foto'],
                    prefix=f"santri_{santri.id}",
                    max_size=(600, 750),
                    square=False,
                )
                if old_foto_name:
                    santri.foto.storage.delete(old_foto_name)
            except ValueError as exc:
                messages.warning(request, f"Foto tidak diperbarui: {exc}")

        santri.save()

        # Update user display name as well
        if santri.user:
            santri.user.first_name = nama_lengkap
            santri.user.phone_number = nomor_telepon
            santri.user.is_active = (status_santri == 'AKTIF')
            santri.user.save(update_fields=['first_name', 'phone_number', 'is_active'])

        log_audit(request.user, 'UPDATE', 'Santri', santri.id, f"Memperbarui data santri {santri.nama_lengkap}", request)
        messages.success(request, f"Data santri {santri.nama_lengkap} berhasil diperbarui.")
        return redirect('santri_detail', santri_id=santri.id)

    daftar_kelas = Kelas.objects.filter(status=True)
    daftar_kamar = Kamar.objects.filter(status=True)
    daftar_ta = TahunAjaran.objects.all()

    return render(request, 'santri/santri_form.html', {
        'action': 'Edit',
        'santri': santri,
        'daftar_kelas': daftar_kelas,
        'daftar_kamar': daftar_kamar,
        'daftar_ta': daftar_ta,
    })


@admin_required
def santri_detail(request, santri_id):
    santri = get_object_or_404(Santri.objects.select_related('kelas', 'kamar', 'tahun_ajaran', 'user'), id=santri_id)
    riwayat_kelas = santri.riwayat_kelas.select_related('kelas', 'tahun_ajaran')
    riwayat_kamar = santri.riwayat_kamar.select_related('kamar')
    riwayat_presensi = santri.riwayat_presensi.select_related('sesi__kegiatan').order_by('-sesi__tanggal', '-waktu_presensi')[:15]
    wali_relations = santri.relasi_orang_tua.select_related('orang_tua')

    return render(request, 'santri/santri_detail.html', {
        'santri': santri,
        'riwayat_kelas': riwayat_kelas,
        'riwayat_kamar': riwayat_kamar,
        'riwayat_presensi': riwayat_presensi,
        'wali_relations': wali_relations,
    })


@admin_required
def santri_toggle_status(request, santri_id):
    santri = get_object_or_404(Santri, id=santri_id)
    if santri.status == 'AKTIF':
        santri.status = 'NONAKTIF'
        if santri.user:
            santri.user.is_active = False
            santri.user.save()
    else:
        santri.status = 'AKTIF'
        if santri.user:
            santri.user.is_active = True
            santri.user.save()
            
    santri.save()
    log_audit(request.user, 'TOGGLE_STATUS', 'Santri', santri.id, f"Mengubah status santri {santri.nama_lengkap} menjadi {santri.status}", request)
    messages.success(request, f"Status santri {santri.nama_lengkap} diubah menjadi {santri.get_status_display()}.")
    return redirect('santri_list')


@admin_required
def santri_export_excel(request):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Data Santri"

    headers = [
        "No", "NIS", "Nama Lengkap", "Jenis Kelamin", "Tempat Lahir", 
        "Tanggal Lahir", "Kelas", "Kamar Asrama", "Tahun Masuk", "No HP", "Status", "Alamat"
    ]
    ws.append(headers)

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="176B45", end_color="176B45", fill_type="solid")

    for col_num in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    santri_list = Santri.objects.select_related('kelas', 'kamar', 'tahun_ajaran').all().order_by('nama_lengkap')
    for idx, s in enumerate(santri_list, start=1):
        row = [
            idx,
            s.nis,
            s.nama_lengkap,
            s.get_jenis_kelamin_display(),
            s.tempat_lahir,
            s.tanggal_lahir.strftime('%d/%m/%Y') if s.tanggal_lahir else '',
            s.kelas.nama_kelas if s.kelas else '-',
            s.kamar.nama_kamar if s.kamar else '-',
            s.tahun_ajaran.nama if s.tahun_ajaran else '-',
            s.nomor_telepon or '-',
            s.get_status_display(),
            s.alamat
        ]
        ws.append(row)

    # Column widths
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = col[0].column_letter
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    timestamp = timezone.now().strftime('%Y%m%d_%H%M')
    response['Content-Disposition'] = f'attachment; filename="data_santri_sijihad_{timestamp}.xlsx"'
    wb.save(response)
    return response
