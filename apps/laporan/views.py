import io
import json
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from django.shortcuts import render
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Count, Q
from apps.accounts.decorators import pengurus_required
from apps.presensi.models import Presensi
from apps.kegiatan.models import Kegiatan
from apps.master_data.models import Kelas, Kamar


def _filter_presensi_qs(request):
    tgl_mulai = request.GET.get('tgl_mulai') or (timezone.localdate() - timezone.timedelta(days=30)).strftime('%Y-%m-%d')
    tgl_selesai = request.GET.get('tgl_selesai') or timezone.localdate().strftime('%Y-%m-%d')
    kegiatan_id = request.GET.get('kegiatan', '')
    kelas_id = request.GET.get('kelas', '')
    kamar_id = request.GET.get('kamar', '')

    qs = Presensi.objects.select_related('santri__kelas', 'santri__kamar', 'sesi__kegiatan').filter(
        sesi__tanggal__gte=tgl_mulai,
        sesi__tanggal__lte=tgl_selesai
    )
    if request.user.role == 'PENGURUS' and not request.user.is_superuser:
        pengurus = getattr(request.user, 'pengurus_profile', None)
        if pengurus:
            if pengurus.tipe_pengurus == 'KAMAR' and pengurus.kamar_binaan.exists():
                qs = qs.filter(santri__kamar__in=pengurus.kamar_binaan.all())
            elif pengurus.tipe_pengurus == 'KELAS' and pengurus.kelas_binaan.exists():
                qs = qs.filter(santri__kelas__in=pengurus.kelas_binaan.all())

    if kegiatan_id:
        qs = qs.filter(sesi__kegiatan_id=kegiatan_id)
    if kelas_id:
        qs = qs.filter(santri__kelas_id=kelas_id)
    if kamar_id:
        qs = qs.filter(santri__kamar_id=kamar_id)

    return qs, tgl_mulai, tgl_selesai, kegiatan_id, kelas_id, kamar_id


@pengurus_required
def laporan_kehadiran(request):
    qs, tgl_mulai, tgl_selesai, kegiatan_id, kelas_id, kamar_id = _filter_presensi_qs(request)

    total_hadir = qs.filter(status='HADIR').count()
    total_terlambat = qs.filter(status='TERLAMBAT').count()
    total_izin = qs.filter(status='IZIN').count()
    total_sakit = qs.filter(status='SAKIT').count()
    total_alfa = qs.filter(status='ALFA').count()

    # Rekap per kegiatan
    rekap_kegiatan = qs.values('sesi__kegiatan__nama').annotate(
        hadir=Count('id', filter=Q(status='HADIR')),
        terlambat=Count('id', filter=Q(status='TERLAMBAT')),
        izin=Count('id', filter=Q(status='IZIN')),
        sakit=Count('id', filter=Q(status='SAKIT')),
        alfa=Count('id', filter=Q(status='ALFA')),
    ).order_by('sesi__kegiatan__nama')

    return render(request, 'laporan/laporan_kehadiran.html', {
        'tgl_mulai': tgl_mulai,
        'tgl_selesai': tgl_selesai,
        'kegiatan_id': kegiatan_id,
        'kelas_id': kelas_id,
        'kamar_id': kamar_id,
        'daftar_kegiatan': Kegiatan.objects.filter(status=True),
        'daftar_kelas': Kelas.objects.filter(status=True),
        'daftar_kamar': Kamar.objects.filter(status=True),
        'total_hadir': total_hadir,
        'total_terlambat': total_terlambat,
        'total_izin': total_izin,
        'total_sakit': total_sakit,
        'total_alfa': total_alfa,
        'rekap_kegiatan': rekap_kegiatan,
        'presensi_list': qs.order_by('-sesi__tanggal')[:100],
        'chart_data_json': json.dumps([total_hadir, total_terlambat, total_izin, total_sakit, total_alfa]),
    })


@pengurus_required
def export_excel_presensi(request):
    qs, tgl_mulai, tgl_selesai, _, _, _ = _filter_presensi_qs(request)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Laporan Kehadiran"

    headers = ["No", "Tanggal", "Kegiatan", "NIS", "Nama Santri", "Kelas", "Kamar", "Status", "Waktu Presensi", "Metode"]
    ws.append(headers)
    header_fill = PatternFill(start_color="123B2A", end_color="123B2A", fill_type="solid")
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for idx, p in enumerate(qs.order_by('-sesi__tanggal'), start=1):
        ws.append([
            idx,
            p.sesi.tanggal.strftime('%d-%m-%Y'),
            p.sesi.kegiatan.nama,
            p.santri.nis,
            p.santri.nama_lengkap,
            p.santri.kelas.nama_kelas if p.santri.kelas else '-',
            p.santri.kamar.nama_kamar if p.santri.kamar else '-',
            p.get_status_display(),
            p.waktu_presensi.strftime('%H:%M:%S') if p.waktu_presensi else '-',
            p.get_metode_display()
        ])

    for col in ws.columns:
        max_len = max(len(str(c.value or '')) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="Laporan_Presensi_SIJIHAD_{tgl_mulai}_sd_{tgl_selesai}.xlsx"'
    wb.save(response)
    return response


@pengurus_required
def export_pdf_presensi(request):
    qs, tgl_mulai, tgl_selesai, _, _, _ = _filter_presensi_qs(request)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), rightMargin=24, leftMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("<b>PONDOK PESANTREN AL-HIKMAH 2 BREBES</b>", styles['Title']))
    elements.append(Paragraph(f"Laporan Kehadiran Santri (SI JIHAD) &mdash; Periode {tgl_mulai} s.d. {tgl_selesai}", styles['Normal']))
    elements.append(Spacer(1, 14))

    data = [["No", "Tanggal", "Kegiatan", "NIS", "Nama Santri", "Kelas", "Status", "Waktu"]]
    for idx, p in enumerate(qs.order_by('-sesi__tanggal')[:300], start=1):
        data.append([
            str(idx),
            p.sesi.tanggal.strftime('%d/%m/%Y'),
            p.sesi.kegiatan.nama[:28],
            p.santri.nis,
            p.santri.nama_lengkap[:26],
            p.santri.kelas.nama_kelas if p.santri.kelas else '-',
            p.status,
            p.waktu_presensi.strftime('%H:%M') if p.waktu_presensi else '-'
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#123B2A')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#EAF3ED')]),
    ]))
    elements.append(table)
    doc.build(elements)

    buf.seek(0)
    response = HttpResponse(buf.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Laporan_Presensi_SIJIHAD_{tgl_mulai}_sd_{tgl_selesai}.pdf"'
    return response
