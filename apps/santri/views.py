import datetime
import io
import re
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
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


def _normalize_excel_header(value):
    return re.sub(r'[^a-z0-9]', '', str(value or '').strip().lower())


def _parse_excel_date(value):
    if value is None or value == '':
        return None
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    raw = str(value).strip()
    if not raw or raw == '-':
        return None
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%Y/%m/%d'):
        try:
            return datetime.datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def _parse_gender(value):
    raw = str(value or '').strip().upper()
    if raw in ('L', 'LK', 'LAKI', 'LAKI-LAKI', 'LAKI LAKI', 'MALE'):
        return 'L'
    if raw in ('P', 'PR', 'PEREMPUAN', 'WANITA', 'FEMALE'):
        return 'P'
    return None


def _parse_status_santri(value):
    raw = str(value or '').strip().upper()
    valid = {'AKTIF', 'LULUS', 'MUTASI', 'NONAKTIF'}
    return raw if raw in valid else 'AKTIF'


@admin_required
def santri_import_template(request):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Template Import Santri"

    headers = [
        "NIS", "Nama Lengkap", "Jenis Kelamin", "Tempat Lahir",
        "Tanggal Lahir", "Alamat", "No HP", "Tanggal Masuk",
        "Kelas", "Kamar", "Tahun Ajaran", "Status",
    ]
    ws.append(headers)

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="176B45", end_color="176B45", fill_type="solid")
    for col_num in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    sample_kelas = Kelas.objects.filter(status=True).values_list('nama_kelas', flat=True).first() or '7A'
    sample_kamar = Kamar.objects.filter(status=True).values_list('nama_kamar', flat=True).first() or 'Al-Farabi 1'
    sample_ta = (
        TahunAjaran.objects.filter(is_active=True).values_list('nama', flat=True).first()
        or TahunAjaran.objects.values_list('nama', flat=True).first()
        or '2025/2026'
    )

    ws.append([
        "CONTOH-2026001", "Ahmad Fauzan", "L", "Brebes",
        "2010-05-14", "Jl. Pesantren No. 10 Brebes", "081234567890", "2025-07-15",
        sample_kelas, sample_kamar, sample_ta, "AKTIF",
    ])

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = max(max_len + 4, 15)

    guide = wb.create_sheet(title="Petunjuk Pengisian")
    guide.append(["Kolom", "Wajib?", "Keterangan & Format"])
    for col_num in range(1, 4):
        c = guide.cell(row=1, column=col_num)
        c.font = header_font
        c.fill = header_fill

    notes = [
        ["NIS", "Ya", "Nomor Induk Santri unik (dipakai juga sebagai username login santri)."],
        ["Nama Lengkap", "Ya", "Nama lengkap santri."],
        ["Jenis Kelamin", "Ya", "Isi L (Laki-laki) atau P (Perempuan)."],
        ["Tempat Lahir", "Ya", "Kota/kabupaten kelahiran (default '-' jika kosong)."],
        ["Tanggal Lahir", "Ya", "Format YYYY-MM-DD (contoh: 2010-05-14) atau DD/MM/YYYY."],
        ["Alamat", "Ya", "Alamat asal lengkap santri."],
        ["No HP", "Tidak", "Nomor WhatsApp/telepon santri atau wali."],
        ["Tanggal Masuk", "Tidak", "Format YYYY-MM-DD (otomatis hari ini jika kosong)."],
        ["Kelas", "Tidak", "Sesuaikan dengan nama kelas yang terdaftar pada sistem."],
        ["Kamar", "Tidak", "Sesuaikan dengan nama kamar yang terdaftar pada sistem."],
        ["Tahun Ajaran", "Tidak", "Contoh: 2025/2026 (mengikuti Tahun Ajaran aktif jika kosong)."],
        ["Status", "Tidak", "AKTIF (default), LULUS, MUTASI, atau NONAKTIF."],
        ["Akun Login", "Otomatis", "Username = NIS, kata sandi awal = santri123 (wajib ubah saat login)."],
    ]
    for item in notes:
        guide.append(item)

    guide.append([])
    guide.append(["Daftar Kelas Aktif", ", ".join(Kelas.objects.filter(status=True).values_list('nama_kelas', flat=True)) or "-"])
    guide.append(["Daftar Kamar Aktif", ", ".join(Kamar.objects.filter(status=True).values_list('nama_kamar', flat=True)) or "-"])
    guide.append(["Daftar Tahun Ajaran", ", ".join(TahunAjaran.objects.values_list('nama', flat=True)) or "-"])

    for col in guide.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        guide.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 18), 70)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response['Content-Disposition'] = 'attachment; filename="template_import_santri_sijihad.xlsx"'
    wb.save(response)
    return response


@admin_required
def santri_import_excel(request):
    import_result = None

    if request.method == 'POST':
        excel_file = request.FILES.get('excel_file')
        update_existing = request.POST.get('update_existing') == '1'

        if not excel_file:
            messages.error(request, "Pilih file Microsoft Excel (.xlsx) terlebih dahulu.")
            return redirect('santri_import_excel')

        if not excel_file.name.lower().endswith('.xlsx'):
            messages.error(request, "Format file harus .xlsx (Microsoft Excel Workbook).")
            return redirect('santri_import_excel')

        if excel_file.size > 5 * 1024 * 1024:
            messages.error(request, "Ukuran file Excel maksimal 5 MB.")
            return redirect('santri_import_excel')

        try:
            wb = openpyxl.load_workbook(excel_file, data_only=True)
            ws = wb['Template Import Santri'] if 'Template Import Santri' in wb.sheetnames else wb.active
        except Exception:
            messages.error(request, "File Excel tidak dapat dibaca. Pastikan file valid menggunakan template .xlsx.")
            return redirect('santri_import_excel')

        rows_iter = ws.iter_rows(values_only=True)
        try:
            raw_headers = next(rows_iter)
        except StopIteration:
            messages.error(request, "Lembar kerja Excel kosong.")
            return redirect('santri_import_excel')

        header_aliases = {
            'nis': 'nis',
            'nomorinduksantri': 'nis',
            'nomorinduksantrinis': 'nis',
            'namalengkap': 'nama_lengkap',
            'nama': 'nama_lengkap',
            'namasantri': 'nama_lengkap',
            'jeniskelamin': 'jenis_kelamin',
            'jk': 'jenis_kelamin',
            'gender': 'jenis_kelamin',
            'tempatlahir': 'tempat_lahir',
            'tmplahir': 'tempat_lahir',
            'tanggallahir': 'tanggal_lahir',
            'tgllahir': 'tanggal_lahir',
            'alamat': 'alamat',
            'alamatlengkap': 'alamat',
            'nohp': 'nomor_telepon',
            'nomortelepon': 'nomor_telepon',
            'telepon': 'nomor_telepon',
            'whatsapp': 'nomor_telepon',
            'hp': 'nomor_telepon',
            'tanggalmasuk': 'tanggal_masuk',
            'tglmasuk': 'tanggal_masuk',
            'kelas': 'kelas',
            'namakelas': 'kelas',
            'kamar': 'kamar',
            'kamarasrama': 'kamar',
            'namakamar': 'kamar',
            'tahunajaran': 'tahun_ajaran',
            'tahunmasuk': 'tahun_ajaran',
            'status': 'status',
        }

        col_map = {}
        for idx, header_val in enumerate(raw_headers):
            key = _normalize_excel_header(header_val)
            canonical = header_aliases.get(key)
            if canonical and canonical not in col_map:
                col_map[canonical] = idx

        if 'nis' not in col_map or 'nama_lengkap' not in col_map:
            messages.error(
                request,
                "Header wajib ('NIS' dan 'Nama Lengkap') tidak ditemukan pada baris pertama Excel. Gunakan template resmi yang tersedia.",
            )
            return redirect('santri_import_excel')

        kelas_lookup = {k.nama_kelas.strip().lower(): k for k in Kelas.objects.all()}
        kamar_lookup = {km.nama_kamar.strip().lower(): km for km in Kamar.objects.all()}
        ta_lookup = {ta.nama.strip().lower(): ta for ta in TahunAjaran.objects.all()}
        default_ta = TahunAjaran.objects.filter(is_active=True).first()

        imported_count = 0
        updated_count = 0
        skipped_count = 0
        row_errors = []

        def _cell(row_vals, field_name):
            idx = col_map.get(field_name)
            if idx is None or idx >= len(row_vals):
                return ''
            return row_vals[idx]

        for row_num, row_vals in enumerate(rows_iter, start=2):
            if not row_vals or all(v is None or str(v).strip() == '' for v in row_vals):
                continue

            nis = str(_cell(row_vals, 'nis') or '').strip()
            if nis.endswith('.0') and nis[:-2].isdigit():
                nis = nis[:-2]
            if nis.upper() == 'CONTOH-2026001':
                skipped_count += 1
                continue

            nama_lengkap = str(_cell(row_vals, 'nama_lengkap') or '').strip()
            if not nis or not nama_lengkap:
                row_errors.append((row_num, nis or '-', "NIS dan Nama Lengkap wajib diisi."))
                continue

            gender = _parse_gender(_cell(row_vals, 'jenis_kelamin'))
            if not gender:
                row_errors.append((row_num, nis, "Jenis Kelamin harus diisi 'L' atau 'P'."))
                continue

            tanggal_lahir = _parse_excel_date(_cell(row_vals, 'tanggal_lahir'))
            if not tanggal_lahir:
                row_errors.append((row_num, nis, "Tanggal Lahir tidak valid (gunakan YYYY-MM-DD atau DD/MM/YYYY)."))
                continue

            tempat_lahir = str(_cell(row_vals, 'tempat_lahir') or '-').strip() or '-'
            alamat = str(_cell(row_vals, 'alamat') or '-').strip() or '-'
            nomor_telepon = str(_cell(row_vals, 'nomor_telepon') or '').strip()
            if nomor_telepon == '-':
                nomor_telepon = ''
            tanggal_masuk = _parse_excel_date(_cell(row_vals, 'tanggal_masuk')) or timezone.localdate()

            kelas_name = str(_cell(row_vals, 'kelas') or '').strip()
            kamar_name = str(_cell(row_vals, 'kamar') or '').strip()
            ta_name = str(_cell(row_vals, 'tahun_ajaran') or '').strip()

            kelas_obj = kelas_lookup.get(kelas_name.lower()) if kelas_name and kelas_name != '-' else None
            kamar_obj = kamar_lookup.get(kamar_name.lower()) if kamar_name and kamar_name != '-' else None
            ta_obj = ta_lookup.get(ta_name.lower()) if ta_name and ta_name != '-' else default_ta
            status_val = _parse_status_santri(_cell(row_vals, 'status'))

            try:
                with transaction.atomic():
                    existing = Santri.objects.filter(nis=nis).select_related('user').first()
                    if existing:
                        if not update_existing:
                            skipped_count += 1
                            row_errors.append((row_num, nis, "NIS sudah terdaftar (dilewati)."))
                            continue

                        existing.nama_lengkap = nama_lengkap
                        existing.jenis_kelamin = gender
                        existing.tempat_lahir = tempat_lahir
                        existing.tanggal_lahir = tanggal_lahir
                        existing.alamat = alamat
                        existing.nomor_telepon = nomor_telepon
                        existing.tanggal_masuk = tanggal_masuk
                        existing.kelas = kelas_obj
                        existing.kamar = kamar_obj
                        existing.tahun_ajaran = ta_obj
                        existing.status = status_val
                        existing.save()

                        if existing.user:
                            existing.user.first_name = nama_lengkap
                            existing.user.phone_number = nomor_telepon
                            existing.user.is_active = (status_val == 'AKTIF')
                            existing.user.save(update_fields=['first_name', 'phone_number', 'is_active'])

                        updated_count += 1
                        continue

                    user_obj = User.objects.filter(username=nis).first()
                    if not user_obj:
                        user_obj = User.objects.create_user(
                            username=nis,
                            password='santri123',
                            role='SANTRI',
                            first_name=nama_lengkap,
                            phone_number=nomor_telepon,
                            must_change_password=True,
                        )
                    elif hasattr(user_obj, 'santri_profile'):
                        skipped_count += 1
                        row_errors.append((row_num, nis, "Username akun sudah terhubung ke data santri lain."))
                        continue

                    santri = Santri.objects.create(
                        user=user_obj,
                        nis=nis,
                        nama_lengkap=nama_lengkap,
                        tempat_lahir=tempat_lahir,
                        tanggal_lahir=tanggal_lahir,
                        jenis_kelamin=gender,
                        alamat=alamat,
                        nomor_telepon=nomor_telepon,
                        tanggal_masuk=tanggal_masuk,
                        kelas=kelas_obj,
                        kamar=kamar_obj,
                        tahun_ajaran=ta_obj,
                        status=status_val,
                    )
                    if kelas_obj and ta_obj:
                        RiwayatKelas.objects.create(
                            santri=santri, kelas=kelas_obj, tahun_ajaran=ta_obj, keterangan="Import Excel"
                        )
                    if kamar_obj:
                        RiwayatKamar.objects.create(
                            santri=santri, kamar=kamar_obj, keterangan="Import Excel"
                        )
                    imported_count += 1
            except Exception as exc:
                row_errors.append((row_num, nis, f"Gagal menyimpan baris: {exc}"))

        log_audit(
            request.user,
            'IMPORT_EXCEL',
            'Santri',
            None,
            f"Impor Excel santri: {imported_count} ditambahkan, {updated_count} diperbarui, {skipped_count} dilewati, {len(row_errors)} catatan",
            request,
        )

        if imported_count or updated_count:
            messages.success(
                request,
                f"Impor selesai: {imported_count} santri baru ditambahkan, {updated_count} diperbarui, {skipped_count} dilewati.",
            )
        else:
            messages.warning(
                request,
                f"Tidak ada data baru ditambahkan ({skipped_count} dilewati, {len(row_errors)} catatan).",
            )

        import_result = {
            'imported': imported_count,
            'updated': updated_count,
            'skipped': skipped_count,
            'errors': row_errors,
        }

    return render(request, 'santri/santri_import.html', {
        'import_result': import_result,
        'daftar_kelas': Kelas.objects.filter(status=True),
        'daftar_kamar': Kamar.objects.filter(status=True),
    })
