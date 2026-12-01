import io
import os
import json
from datetime import datetime
from xml.sax.saxutils import escape
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, KeepTogether
)
from django.conf import settings
from django.shortcuts import render
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Count, Q
from apps.accounts.decorators import pengurus_required
from apps.presensi.models import Presensi
from apps.kegiatan.models import Kegiatan
from apps.master_data.models import Kelas, Kamar


class _NumberedCanvas(canvas.Canvas):
    """Canvas subclass to stamp 'Halaman X dari Y' and footer on every PDF page."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(total_pages)
            super().showPage()
        super().save()

    def _draw_footer(self, total_pages):
        page_num = self._pageNumber
        width, _ = landscape(A4)
        self.saveState()
        self.setStrokeColor(colors.HexColor('#D0DDD5'))
        self.setLineWidth(0.6)
        self.line(32, 30, width - 32, 30)

        self.setFont('Helvetica', 7.5)
        self.setFillColor(colors.HexColor('#5A6B61'))
        self.drawString(32, 18, "SI JIHAD — Pondok Pesantren Al-Hikmah 2 Brebes | Dokumen Resmi Sistem Presensi")
        self.drawRightString(width - 32, 18, f"Halaman {page_num} dari {total_pages}")
        self.restoreState()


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


def _fmt_date_id(date_str):
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').strftime('%d/%m/%Y')
    except Exception:
        return date_str


@pengurus_required
def export_pdf_presensi(request):
    qs, tgl_mulai, tgl_selesai, kegiatan_id, kelas_id, kamar_id = _filter_presensi_qs(request)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        rightMargin=32,
        leftMargin=32,
        topMargin=28,
        bottomMargin=42,
        title=f"Laporan Kehadiran Santri SI JIHAD ({tgl_mulai} s.d. {tgl_selesai})",
        author="SI JIHAD - Pondok Pesantren Al-Hikmah 2 Brebes",
    )

    DARK_GREEN = colors.HexColor('#123B2A')
    PRIMARY_GREEN = colors.HexColor('#176B45')
    GOLD = colors.HexColor('#D6AE55')
    LIGHT_GREEN = colors.HexColor('#EAF3ED')
    ALT_ROW = colors.HexColor('#F6FAF7')
    BORDER_COLOR = colors.HexColor('#D4E0D8')
    MUTED_TEXT = colors.HexColor('#5A6B61')

    base_styles = getSampleStyleSheet()
    elements = []

    # Custom Paragraph Styles
    style_yayasan = ParagraphStyle('KopYayasan', parent=base_styles['Normal'], fontName='Helvetica-Bold', fontSize=9.5, leading=12, textColor=PRIMARY_GREEN, alignment=TA_CENTER)
    style_pesantren = ParagraphStyle('KopPesantren', parent=base_styles['Normal'], fontName='Helvetica-Bold', fontSize=15, leading=18, textColor=DARK_GREEN, alignment=TA_CENTER)
    style_sub = ParagraphStyle('KopSub', parent=base_styles['Normal'], fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=colors.HexColor('#9C7A2B'), alignment=TA_CENTER)
    style_alamat = ParagraphStyle('KopAlamat', parent=base_styles['Normal'], fontName='Helvetica', fontSize=8, leading=11, textColor=MUTED_TEXT, alignment=TA_CENTER)

    style_doc_title = ParagraphStyle('DocTitle', parent=base_styles['Normal'], fontName='Helvetica-Bold', fontSize=12, leading=16, textColor=DARK_GREEN, alignment=TA_CENTER)
    style_meta_label = ParagraphStyle('MetaLabel', parent=base_styles['Normal'], fontName='Helvetica-Bold', fontSize=8, leading=11, textColor=DARK_GREEN)
    style_meta_val = ParagraphStyle('MetaVal', parent=base_styles['Normal'], fontName='Helvetica', fontSize=8, leading=11, textColor=colors.HexColor('#222222'))

    style_section = ParagraphStyle('SectionTitle', parent=base_styles['Normal'], fontName='Helvetica-Bold', fontSize=9.5, leading=13, textColor=DARK_GREEN)
    style_th = ParagraphStyle('TH', parent=base_styles['Normal'], fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.white, alignment=TA_CENTER)
    style_th_left = ParagraphStyle('THLeft', parent=style_th, alignment=TA_LEFT)
    style_cell = ParagraphStyle('Cell', parent=base_styles['Normal'], fontName='Helvetica', fontSize=8, leading=10.5, textColor=colors.HexColor('#1F2933'))
    style_cell_center = ParagraphStyle('CellCenter', parent=style_cell, alignment=TA_CENTER)
    style_cell_bold = ParagraphStyle('CellBold', parent=style_cell, fontName='Helvetica-Bold', textColor=DARK_GREEN)

    # 1. Kop Surat Resmi + Logo
    logo_path = os.path.join(settings.BASE_DIR, 'static', 'img', 'logo.png')
    logo_flowable = Spacer(52, 52)
    if os.path.exists(logo_path):
        logo_flowable = Image(logo_path, width=54, height=54, mask='auto')
        logo_flowable.hAlign = 'CENTER'

    kop_center = [
        Paragraph("YAYASAN PENDIDIKAN PONDOK PESANTREN", style_yayasan),
        Paragraph("PONDOK PESANTREN AL-HIKMAH 2 BREBES", style_pesantren),
        Paragraph("SI JIHAD &mdash; Sistem Informasi Jejak Kehadiran dan Administrasi Digital", style_sub),
        Paragraph("Jl. Raya Benda, Kec. Sirampog, Kab. Brebes, Jawa Tengah 52272 &bull; Website: alhikmah2.net", style_alamat),
    ]

    kop_table = Table([[logo_flowable, kop_center, Spacer(54, 1)]], colWidths=[65, 647, 65])
    kop_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (0, 0), 'CENTER'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(kop_table)

    # Double Garis Kop Surat (Hijau Gelap + Emas)
    divider = Table([[""], [""]], colWidths=[777], rowHeights=[2, 2])
    divider.setStyle(TableStyle([
        ('LINEABOVE', (0, 0), (-1, 0), 2.0, DARK_GREEN),
        ('LINEABOVE', (0, 1), (-1, 1), 0.9, GOLD),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    elements.append(divider)
    elements.append(Spacer(1, 10))

    # 2. Judul Laporan & Info Filter
    elements.append(Paragraph("LAPORAN REKAPITULASI KEHADIRAN SANTRI", style_doc_title))
    elements.append(Spacer(1, 8))

    kegiatan_label = "Semua Kegiatan"
    if kegiatan_id:
        k_obj = Kegiatan.objects.filter(pk=kegiatan_id).first()
        if k_obj:
            kegiatan_label = k_obj.nama

    kelas_label = "Semua Kelas"
    if kelas_id:
        kl_obj = Kelas.objects.filter(pk=kelas_id).first()
        if kl_obj:
            kelas_label = kl_obj.nama_kelas

    kamar_label = "Semua Kamar"
    if kamar_id:
        km_obj = Kamar.objects.filter(pk=kamar_id).first()
        if km_obj:
            kamar_label = km_obj.nama_kamar

    now_local = timezone.localtime(timezone.now())
    pencetak = request.user.get_full_name() or request.user.username

    meta_data = [
        [
            Paragraph("Periode Laporan", style_meta_label),
            Paragraph(f": {escape(_fmt_date_id(tgl_mulai))} s.d. {escape(_fmt_date_id(tgl_selesai))}", style_meta_val),
            Paragraph("Filter Kegiatan", style_meta_label),
            Paragraph(f": {escape(kegiatan_label)}", style_meta_val),
        ],
        [
            Paragraph("Filter Kelas", style_meta_label),
            Paragraph(f": {escape(kelas_label)}", style_meta_val),
            Paragraph("Filter Kamar", style_meta_label),
            Paragraph(f": {escape(kamar_label)}", style_meta_val),
        ],
        [
            Paragraph("Dicetak Oleh", style_meta_label),
            Paragraph(f": {escape(pencetak)}", style_meta_val),
            Paragraph("Waktu Cetak", style_meta_label),
            Paragraph(f": {now_local.strftime('%d/%m/%Y %H:%M WIB')}", style_meta_val),
        ],
    ]
    meta_table = Table(meta_data, colWidths=[95, 293.5, 95, 293.5])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), LIGHT_GREEN),
        ('BOX', (0, 0), (-1, -1), 0.75, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, BORDER_COLOR),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 10))

    # 3. Ringkasan Statistik (Summary Strip)
    status_counts_qs = qs.values('status').annotate(total=Count('id'))
    counts = {row['status']: row['total'] for row in status_counts_qs}
    total_all = sum(counts.values())
    c_hadir = counts.get('HADIR', 0)
    c_terlambat = counts.get('TERLAMBAT', 0)
    c_izin = counts.get('IZIN', 0)
    c_sakit = counts.get('SAKIT', 0)
    c_alfa = counts.get('ALFA', 0)
    pct_hadir = round((c_hadir / total_all) * 100, 1) if total_all else 0

    def _stat_cell(label, val, color_hex):
        return Paragraph(
            f"<font size='7.5' color='#5A6B61'>{label}</font><br/>"
            f"<font size='11.5' color='{color_hex}'><b>{val}</b></font>",
            style_cell_center
        )

    stat_table = Table([[
        _stat_cell("TOTAL DATA", f"{total_all}", "#123B2A"),
        _stat_cell("HADIR", f"{c_hadir} ({pct_hadir}%)", "#176B45"),
        _stat_cell("TERLAMBAT", f"{c_terlambat}", "#B7791F"),
        _stat_cell("IZIN", f"{c_izin}", "#0C63E4"),
        _stat_cell("SAKIT", f"{c_sakit}", "#856404"),
        _stat_cell("ALFA", f"{c_alfa}", "#C92A2A"),
    ]], colWidths=[129.5] * 6)
    stat_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
        ('BOX', (0, 0), (-1, -1), 0.75, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('LINEABOVE', (0, 0), (0, 0), 2.5, DARK_GREEN),
        ('LINEABOVE', (1, 0), (1, 0), 2.5, PRIMARY_GREEN),
        ('LINEABOVE', (2, 0), (2, 0), 2.5, GOLD),
        ('LINEABOVE', (3, 0), (3, 0), 2.5, colors.HexColor('#0D6EFD')),
        ('LINEABOVE', (4, 0), (4, 0), 2.5, colors.HexColor('#FFC107')),
        ('LINEABOVE', (5, 0), (5, 0), 2.5, colors.HexColor('#DC3545')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(stat_table)
    elements.append(Spacer(1, 12))

    # 4. Rekapitulasi Per Kegiatan
    rekap_kegiatan = list(qs.values('sesi__kegiatan__nama').annotate(
        hadir=Count('id', filter=Q(status='HADIR')),
        terlambat=Count('id', filter=Q(status='TERLAMBAT')),
        izin=Count('id', filter=Q(status='IZIN')),
        sakit=Count('id', filter=Q(status='SAKIT')),
        alfa=Count('id', filter=Q(status='ALFA')),
        total=Count('id'),
    ).order_by('sesi__kegiatan__nama'))

    if rekap_kegiatan:
        elements.append(Paragraph("A. Rekapitulasi Per Kegiatan", style_section))
        elements.append(Spacer(1, 5))
        rekap_rows = [[
            Paragraph("No", style_th),
            Paragraph("Nama Kegiatan", style_th_left),
            Paragraph("Hadir", style_th),
            Paragraph("Terlambat", style_th),
            Paragraph("Izin", style_th),
            Paragraph("Sakit", style_th),
            Paragraph("Alfa", style_th),
            Paragraph("Total", style_th),
        ]]
        for idx, rk in enumerate(rekap_kegiatan, start=1):
            rekap_rows.append([
                Paragraph(str(idx), style_cell_center),
                Paragraph(escape(rk['sesi__kegiatan__nama']), style_cell_bold),
                Paragraph(str(rk['hadir']), style_cell_center),
                Paragraph(str(rk['terlambat']), style_cell_center),
                Paragraph(str(rk['izin']), style_cell_center),
                Paragraph(str(rk['sakit']), style_cell_center),
                Paragraph(str(rk['alfa']), style_cell_center),
                Paragraph(f"<b>{rk['total']}</b>", style_cell_center),
            ])
        rekap_table = Table(rekap_rows, colWidths=[35, 342, 65, 75, 65, 65, 65, 65], repeatRows=1)
        rekap_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), DARK_GREEN),
            ('LINEBELOW', (0, 0), (-1, 0), 1.5, GOLD),
            ('BOX', (0, 0), (-1, -1), 0.75, BORDER_COLOR),
            ('INNERGRID', (0, 0), (-1, -1), 0.4, BORDER_COLOR),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, ALT_ROW]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(rekap_table)
        elements.append(Spacer(1, 14))

    # 5. Tabel Detail Data Kehadiran Santri
    elements.append(Paragraph("B. Detail Data Kehadiran Santri" if rekap_kegiatan else "Detail Data Kehadiran Santri", style_section))
    elements.append(Spacer(1, 5))

    STATUS_COLORS = {
        'HADIR': '#176B45',
        'TERLAMBAT': '#B7791F',
        'IZIN': '#0C63E4',
        'SAKIT': '#856404',
        'ALFA': '#C92A2A',
        'BELUM_PRESENSI': '#5A6B61',
    }

    detail_rows = [[
        Paragraph("No", style_th),
        Paragraph("Tanggal", style_th),
        Paragraph("Kegiatan", style_th_left),
        Paragraph("NIS", style_th),
        Paragraph("Nama Santri", style_th_left),
        Paragraph("Kelas", style_th_left),
        Paragraph("Kamar", style_th_left),
        Paragraph("Status", style_th),
        Paragraph("Waktu", style_th),
    ]]

    records = list(qs.order_by('-sesi__tanggal', 'santri__nama_lengkap')[:1000])
    if records:
        for idx, p in enumerate(records, start=1):
            status_color = STATUS_COLORS.get(p.status, '#222222')
            status_text = escape(p.get_status_display())
            waktu_str = timezone.localtime(p.waktu_presensi).strftime('%H:%M WIB') if p.waktu_presensi else '-'
            kelas_str = p.santri.kelas.nama_kelas if p.santri.kelas else '-'
            kamar_str = p.santri.kamar.nama_kamar if p.santri.kamar else '-'

            detail_rows.append([
                Paragraph(str(idx), style_cell_center),
                Paragraph(p.sesi.tanggal.strftime('%d/%m/%Y'), style_cell_center),
                Paragraph(escape(p.sesi.kegiatan.nama), style_cell),
                Paragraph(escape(p.santri.nis), style_cell_center),
                Paragraph(escape(p.santri.nama_lengkap), style_cell_bold),
                Paragraph(escape(kelas_str), style_cell),
                Paragraph(escape(kamar_str), style_cell),
                Paragraph(f"<font color='{status_color}'><b>{status_text}</b></font>", style_cell_center),
                Paragraph(waktu_str, style_cell_center),
            ])
        detail_table = Table(detail_rows, colWidths=[30, 62, 138, 68, 142, 82, 107, 88, 60], repeatRows=1)
        detail_style = [
            ('BACKGROUND', (0, 0), (-1, 0), DARK_GREEN),
            ('LINEBELOW', (0, 0), (-1, 0), 1.5, GOLD),
            ('BOX', (0, 0), (-1, -1), 0.75, BORDER_COLOR),
            ('INNERGRID', (0, 0), (-1, -1), 0.4, BORDER_COLOR),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, ALT_ROW]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ]
    else:
        detail_rows.append([
            Paragraph("Belum ada data kehadiran santri pada periode atau filter yang dipilih.", style_cell_center),
            "", "", "", "", "", "", "", ""
        ])
        detail_table = Table(detail_rows, colWidths=[30, 62, 138, 68, 142, 82, 107, 88, 60], repeatRows=1)
        detail_style = [
            ('BACKGROUND', (0, 0), (-1, 0), DARK_GREEN),
            ('LINEBELOW', (0, 0), (-1, 0), 1.5, GOLD),
            ('SPAN', (0, 1), (-1, 1)),
            ('BOX', (0, 0), (-1, -1), 0.75, BORDER_COLOR),
            ('INNERGRID', (0, 0), (-1, 0), 0.4, BORDER_COLOR),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]

    detail_table.setStyle(TableStyle(detail_style))
    elements.append(detail_table)
    elements.append(Spacer(1, 18))

    # 6. Blok Tanda Tangan Resmi
    BULAN_ID = [
        '', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
        'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
    ]
    tgl_ttd_str = f"{now_local.day:02d} {BULAN_ID[now_local.month]} {now_local.year}"
    style_ttd = ParagraphStyle('TTD', parent=base_styles['Normal'], fontName='Helvetica', fontSize=8.5, leading=13, alignment=TA_CENTER, textColor=colors.HexColor('#222222'))
    ttd_block = Paragraph(
        f"Brebes, {tgl_ttd_str}<br/>"
        "Mengetahui,<br/>"
        "<b>Administrator / Pengurus Pesantren</b><br/><br/><br/><br/>"
        f"<u><b>{escape(pencetak)}</b></u>",
        style_ttd
    )
    ttd_table = Table([[Spacer(517, 1), ttd_block]], colWidths=[517, 260])
    ttd_table.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    elements.append(KeepTogether([ttd_table]))

    doc.build(elements, canvasmaker=_NumberedCanvas)

    buf.seek(0)
    response = HttpResponse(buf.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Laporan_Presensi_SIJIHAD_{tgl_mulai}_sd_{tgl_selesai}.pdf"'
    return response
