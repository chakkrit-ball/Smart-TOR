"""
excel_export.py
ส่งออกแผนการดำเนินงาน (TOR) เป็นไฟล์ Excel (.xlsx) พร้อม 3 Sheet:
  - Sheet 1: ข้อมูลโครงการ (Project Overview)
  - Sheet 2: แผน Milestones + Gantt แบบง่าย
  - Sheet 3: ทีมงาน (Resource Team)
ใช้ openpyxl ซึ่งมักถูก install พร้อมกับ pandas อยู่แล้ว
"""
import io
from datetime import datetime

try:
    import openpyxl
    from openpyxl import Workbook
    from openpyxl.styles import (
        PatternFill, Font, Alignment, Border, Side, GradientFill
    )
    from openpyxl.utils import get_column_letter
    _OPENPYXL_AVAILABLE = True
except ImportError:
    _OPENPYXL_AVAILABLE = False


# ─────────────────────────────────────────────────────────────
# Color Palette
# ─────────────────────────────────────────────────────────────
CLR_HEADER_BG   = "1A4570"   # Dark navy — header rows
CLR_HEADER_FG   = "FFFFFF"   # White text
CLR_TITLE_BG    = "1A6C9A"   # Medium blue — section titles
CLR_ACCENT_BG   = "2196A6"   # Teal — milestone row accent
CLR_ALT_ROW     = "EBF2FA"   # Light blue-grey — alternating rows
CLR_WARNING_BG  = "FFF3CD"   # Amber — warning rows
CLR_WARNING_FG  = "856404"   # Dark amber text
CLR_OK_FG       = "155724"   # Dark green text
CLR_GANTT       = "2196A6"   # Gantt bar color
CLR_BORDER      = "B0C4D8"   # Subtle border


def _make_fill(hex_color: str) -> PatternFill:
    return PatternFill(start_color=hex_color, end_color=hex_color, fill_type="solid")


def _make_border() -> Border:
    side = Side(style="thin", color=CLR_BORDER)
    return Border(left=side, right=side, top=side, bottom=side)


def _make_header_font(size: int = 11, bold: bool = True, color: str = CLR_HEADER_FG) -> Font:
    return Font(name="Calibri", size=size, bold=bold, color=color)


def _apply_header_row(ws, row: int, values: list, col_start: int = 1,
                      bg: str = CLR_HEADER_BG, fg: str = CLR_HEADER_FG,
                      font_size: int = 11):
    """Apply header styling to a single row."""
    fill = _make_fill(bg)
    font = _make_header_font(size=font_size, color=fg)
    border = _make_border()
    for col_i, val in enumerate(values, start=col_start):
        cell = ws.cell(row=row, column=col_i, value=val)
        cell.fill = fill
        cell.font = font
        cell.border = border
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _apply_data_row(ws, row: int, values: list, col_start: int = 1,
                    alt: bool = False, bold_first: bool = False,
                    warn: bool = False):
    """Apply standard or alternating-row styling."""
    if warn:
        fill = _make_fill(CLR_WARNING_BG)
        fg   = CLR_WARNING_FG
    elif alt:
        fill = _make_fill(CLR_ALT_ROW)
        fg   = "000000"
    else:
        fill = PatternFill(fill_type=None)
        fg   = "000000"
    border = _make_border()

    for col_i, val in enumerate(values, start=col_start):
        cell = ws.cell(row=row, column=col_i, value=val)
        cell.fill = fill
        cell.border = border
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        is_bold = bold_first and col_i == col_start
        cell.font = Font(name="Calibri", size=11, bold=is_bold, color=fg)


def _auto_col_width(ws, max_width: int = 60):
    """Auto-size all columns based on content (approximate)."""
    for col_cells in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col_cells[0].column)
        for cell in col_cells:
            try:
                cell_len = len(str(cell.value)) if cell.value else 0
                max_len = max(max_len, cell_len)
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max_len + 4, max_width)


# ─────────────────────────────────────────────────────────────
# Sheet 1: Project Overview
# ─────────────────────────────────────────────────────────────

def _build_overview_sheet(ws, tor_data: dict, now_str: str):
    ws.title = "📋 ข้อมูลโครงการ"
    ws.sheet_view.showGridLines = False

    # ── Title Banner ────────────────────────────────────────
    ws.merge_cells("A1:C1")
    title_cell = ws["A1"]
    title_cell.value = "📋 แผนการดำเนินงาน — Smart TOR Generator"
    title_cell.fill = _make_fill(CLR_HEADER_BG)
    title_cell.font = Font(name="Calibri", size=16, bold=True, color=CLR_HEADER_FG)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 36

    ws.merge_cells("A2:C2")
    sub_cell = ws["A2"]
    sub_cell.value = f"สร้างเมื่อ: {now_str}"
    sub_cell.fill = _make_fill(CLR_TITLE_BG)
    sub_cell.font = Font(name="Calibri", size=10, italic=True, color=CLR_HEADER_FG)
    sub_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 22

    # ── Column Header ─────────────────────────────────────
    _apply_header_row(ws, row=4, values=["หัวข้อ", "รายละเอียด", ""], font_size=11)
    ws.row_dimensions[4].height = 24

    # ── Data ──────────────────────────────────────────────
    budget_fmt = f"{tor_data.get('budget', 0):,.2f} บาท"
    rows = [
        ("ชื่อโครงการ",          tor_data.get("project_name", "")),
        ("หลักการและเหตุผล",     tor_data.get("background", "")),
        ("วัตถุประสงค์",          tor_data.get("objectives", "")),
        ("ขอบเขตของงาน",         tor_data.get("scope", "")),
        ("ผลที่คาดว่าจะได้รับ",   tor_data.get("expected_outcomes", "")
                                  or tor_data.get("deliverables", "")),
        ("งบประมาณ (บาท)",       budget_fmt),
        ("ระยะเวลาดำเนินงาน",    tor_data.get("timeline", "")),
        ("มีการจัดซื้อ Server",   "✅ ใช่" if tor_data.get("has_server") else "❌ ไม่มี"),
        ("สถานะโครงการ",         tor_data.get("status", "")),
    ]

    for idx, (label, value) in enumerate(rows, start=5):
        alt = (idx % 2 == 0)
        _apply_data_row(ws, row=idx, values=[label, value, ""],
                        alt=alt, bold_first=True)
        ws.row_dimensions[idx].height = 20

    next_row = 5 + len(rows)

    # ── Server Details Section ────────────────────────────
    if tor_data.get("has_server"):
        sd = tor_data.get("server_details", {}) or {}
        next_row += 1  # blank row

        # Section header
        ws.merge_cells(f"A{next_row}:C{next_row}")
        sec = ws[f"A{next_row}"]
        sec.value = "⚙️ รายละเอียด Server"
        sec.fill = _make_fill(CLR_ACCENT_BG)
        sec.font = Font(name="Calibri", size=12, bold=True, color=CLR_HEADER_FG)
        sec.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[next_row].height = 24
        next_row += 1

        server_rows = [
            ("จำนวนเครื่อง",  str(sd.get("qty", "-"))),
            ("CPU (Cores)",    str(sd.get("cpu", "-"))),
            ("RAM (GB)",       str(sd.get("ram", "-"))),
            ("Storage (TB)",   str(sd.get("storage", "-"))),
        ]
        for idx2, (label, value) in enumerate(server_rows):
            alt = (idx2 % 2 == 0)
            _apply_data_row(ws, row=next_row, values=[label, value, ""],
                            alt=alt, bold_first=True)
            ws.row_dimensions[next_row].height = 20
            next_row += 1

    # ── Column Widths ─────────────────────────────────────
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 60
    ws.column_dimensions["C"].width = 5


# ─────────────────────────────────────────────────────────────
# Sheet 2: Milestones + Gantt
# ─────────────────────────────────────────────────────────────

def _build_milestones_sheet(ws, milestones: list):
    ws.title = "📅 แผน Milestones"
    ws.sheet_view.showGridLines = False

    # ── Title ─────────────────────────────────────────────
    ws.merge_cells("A1:E1")
    title_cell = ws["A1"]
    title_cell.value = "📅 แผนการดำเนินงาน (Milestones & Gantt)"
    title_cell.fill = _make_fill(CLR_HEADER_BG)
    title_cell.font = Font(name="Calibri", size=14, bold=True, color=CLR_HEADER_FG)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32

    # ── Column Headers ────────────────────────────────────
    headers = ["#", "ขั้นตอนการดำเนินงาน", "ระยะเวลาโดยประมาณ", "Gantt (แบบง่าย)", "สถานะ"]
    _apply_header_row(ws, row=2, values=headers, font_size=11)
    ws.row_dimensions[2].height = 24

    # Build simple Gantt bars (proportional blocks based on order)
    total = len(milestones) if milestones else 1
    gantt_width = 20  # total characters for the bar

    for idx, milestone in enumerate(milestones, start=1):
        row_num = idx + 2
        alt = (idx % 2 == 0)

        # Gantt: filled blocks proportional to position
        filled = round((idx / total) * gantt_width)
        gantt_bar = "█" * filled + "░" * (gantt_width - filled)

        values = [
            str(idx),
            milestone.get("step", ""),
            milestone.get("duration", ""),
            gantt_bar,
            "📌 กำหนดการ",
        ]
        _apply_data_row(ws, row=row_num, values=values, alt=alt)

        # Gantt bar cell special styling
        gantt_cell = ws.cell(row=row_num, column=4)
        gantt_cell.font = Font(name="Consolas", size=10, color=CLR_GANTT)
        ws.row_dimensions[row_num].height = 22

    # ── Column Widths ─────────────────────────────────────
    ws.column_dimensions["A"].width = 5
    ws.column_dimensions["B"].width = 45
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 24
    ws.column_dimensions["E"].width = 16


# ─────────────────────────────────────────────────────────────
# Sheet 3: Resource Team
# ─────────────────────────────────────────────────────────────

def _build_team_sheet(ws, resource_team: dict, resource_warnings: list):
    ws.title = "👥 ทีมงาน"
    ws.sheet_view.showGridLines = False

    # ── Title ─────────────────────────────────────────────
    ws.merge_cells("A1:D1")
    title_cell = ws["A1"]
    title_cell.value = "👥 แผนกำลังพล (Resource Plan)"
    title_cell.fill = _make_fill(CLR_HEADER_BG)
    title_cell.font = Font(name="Calibri", size=14, bold=True, color=CLR_HEADER_FG)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32

    # ── Column Headers ────────────────────────────────────
    headers = ["ตำแหน่ง", "จำนวนที่ต้องการ (คน)", "สถานะ", "หมายเหตุ"]
    _apply_header_row(ws, row=2, values=headers, font_size=11)
    ws.row_dimensions[2].height = 24

    # Build warning lookup
    warn_roles = set()
    for w in (resource_warnings or []):
        for role in resource_team:
            if role in w:
                warn_roles.add(role)

    for idx, (role, count) in enumerate(resource_team.items(), start=1):
        row_num = idx + 2
        is_warn = role in warn_roles
        is_zero = count == 0
        alt = (idx % 2 == 0)

        if is_zero:
            status = "—"
            note   = "ไม่ต้องการ"
        elif is_warn:
            status = "⚠️ ขาดแคลน"
            note   = "ทรัพยากรไม่เพียงพอ"
        else:
            status = "✅ พอเพียง"
            note   = ""

        values = [role, count, status, note]
        _apply_data_row(ws, row=row_num, values=values,
                        alt=alt, bold_first=True, warn=is_warn)
        ws.row_dimensions[row_num].height = 22

    # ── Warning Notes Section ─────────────────────────────
    if resource_warnings:
        next_row = len(resource_team) + 4
        ws.merge_cells(f"A{next_row}:D{next_row}")
        hdr = ws[f"A{next_row}"]
        hdr.value = "⚠️ คำเตือนทรัพยากร"
        hdr.fill = _make_fill(CLR_WARNING_BG)
        hdr.font = Font(name="Calibri", size=11, bold=True, color=CLR_WARNING_FG)
        hdr.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[next_row].height = 22
        next_row += 1

        for warn_text in resource_warnings:
            ws.merge_cells(f"A{next_row}:D{next_row}")
            cell = ws[f"A{next_row}"]
            cell.value = warn_text
            cell.fill = _make_fill(CLR_WARNING_BG)
            cell.font = Font(name="Calibri", size=10, color=CLR_WARNING_FG)
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            ws.row_dimensions[next_row].height = 20
            next_row += 1

    # ── Column Widths ─────────────────────────────────────
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 28


# ─────────────────────────────────────────────────────────────
# Main Public Function
# ─────────────────────────────────────────────────────────────

def generate_excel_export(
    tor_data: dict,
    milestones: list,
    resource_team: dict,
    resource_warnings: list | None = None,
) -> bytes:
    """
    สร้างไฟล์ Excel (.xlsx) และส่งคืนเป็น bytes สำหรับ Streamlit download_button

    Parameters:
        tor_data          : dict ข้อมูล TOR (project_name, budget, ...)
        milestones        : list of {"step": str, "duration": str}
        resource_team     : dict {"ตำแหน่ง": จำนวน, ...}
        resource_warnings : list of warning strings

    Returns:
        bytes ของไฟล์ .xlsx

    Raises:
        ImportError: หากไม่มี openpyxl ให้ install ด้วย: pip install openpyxl
    """
    if not _OPENPYXL_AVAILABLE:
        raise ImportError(
            "ไม่พบ Library openpyxl — กรุณาติดตั้งด้วย: pip install openpyxl"
        )

    resource_warnings = resource_warnings or []
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M น.")

    wb = Workbook()

    # ── Build each sheet ─────────────────────────────────
    ws1 = wb.active
    _build_overview_sheet(ws1, tor_data, now_str)

    ws2 = wb.create_sheet()
    _build_milestones_sheet(ws2, milestones)

    ws3 = wb.create_sheet()
    _build_team_sheet(ws3, resource_team, resource_warnings)

    # ── Set first sheet as active ─────────────────────────
    wb.active = ws1

    # ── Serialize to bytes ─────────────────────────────────
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()


def generate_excel_filename(tor_data: dict) -> str:
    """สร้างชื่อไฟล์ Excel ที่เหมาะสม"""
    project_name = tor_data.get("project_name", "โครงการ")
    # Clean filename: remove chars not suitable for filenames
    safe_name = "".join(c if c.isalnum() or c in " _-" else "_" for c in project_name)
    safe_name = safe_name.strip().replace(" ", "_")[:40]
    date_str = datetime.now().strftime("%Y%m%d")
    return f"TOR_{safe_name}_{date_str}.xlsx"
