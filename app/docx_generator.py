"""
docx_generator.py
Generates a formatted TOR Word (.docx) document using python-docx.
"""
import io
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def _set_cell_background(cell, color_hex: str):
    """Helper to set table cell background color."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), color_hex)
    tcPr.append(shd)


def _add_heading(doc: Document, text: str, level: int = 1):
    """Add a styled heading."""
    p = doc.add_heading(text, level=level)
    if level == 1:
        p.runs[0].font.color.rgb = RGBColor(0x17, 0x3F, 0x5F)
    elif level == 2:
        p.runs[0].font.color.rgb = RGBColor(0x1A, 0x6A, 0x9A)
    return p


def _add_section(doc: Document, title: str, content: str):
    """Add a numbered section with a title and body text."""
    _add_heading(doc, title, level=2)
    para = doc.add_paragraph(content.strip() if content else "-")
    para.style.font.size = Pt(14)
    para.paragraph_format.space_after = Pt(8)
    doc.add_paragraph()  # spacer


def generate_tor_docx(tor_data: dict) -> bytes:
    """
    Create a professional TOR Word document from the given data.
    Returns raw bytes of the .docx file.
    """
    doc = Document()

    # --- Document Margins ---
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3)
        section.right_margin = Cm(2)

    # --- Title Block ---
    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_para.add_run("ขอบเขตของงาน (Terms of Reference)")
    run.bold = True
    run.font.size = Pt(20)
    run.font.color.rgb = RGBColor(0x17, 0x3F, 0x5F)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_run = subtitle.add_run(f"โครงการ: {tor_data.get('project_name', '')}")
    sub_run.bold = True
    sub_run.font.size = Pt(16)
    sub_run.font.color.rgb = RGBColor(0x1A, 0x6A, 0x9A)

    doc.add_paragraph()  # spacer

    # --- Divider Line via table trick ---
    tbl = doc.add_table(rows=1, cols=1)
    tbl.style = 'Table Grid'
    cell = tbl.cell(0, 0)
    _set_cell_background(cell, '17' + '3F' + '5F')
    cell.paragraphs[0].paragraph_format.space_before = Pt(0)
    cell.paragraphs[0].paragraph_format.space_after = Pt(0)
    doc.add_paragraph()

    # --- Section 1: ชื่อโครงการ ---
    _add_section(doc, "1. ชื่อโครงการ", tor_data.get('project_name', ''))

    # --- Section 2: หลักการและเหตุผล ---
    _add_section(doc, "2. หลักการและเหตุผล", tor_data.get('background', ''))

    # --- Section 3: วัตถุประสงค์ ---
    _add_section(doc, "3. วัตถุประสงค์", tor_data.get('objectives', ''))

    # --- Section 4: ขอบเขตงาน ---
    _add_section(doc, "4. ขอบเขตของงาน (Scope of Work)", tor_data.get('scope', ''))

    # --- Section 5: ผลที่คาดว่าจะได้รับ ---
    _add_section(doc, "5. ผลที่คาดว่าจะได้รับ", tor_data.get('expected_outcomes', '') or tor_data.get('deliverables', ''))

    # --- Section 6: งบประมาณ ---
    budget_val = tor_data.get('budget', 0)
    budget_text = f"{budget_val:,.2f} บาท"
    _add_section(doc, "6. งบประมาณ", budget_text)

    # --- Section 7: ระยะเวลาดำเนินงาน ---
    _add_section(doc, "7. ระยะเวลาดำเนินงาน", tor_data.get('timeline', ''))

    # --- Server Spec (if applicable) ---
    server_details = tor_data.get('server_details')
    if tor_data.get('has_server') and server_details:
        _add_heading(doc, "8. รายละเอียดเครื่อง Server ที่จัดซื้อ", level=2)
        tbl2 = doc.add_table(rows=5, cols=2)
        tbl2.style = 'Table Grid'
        headers = ["รายการ", "ข้อมูล"]
        rows_data = [
            ("จำนวนเครื่อง", f"{server_details.get('qty', '-')} เครื่อง"),
            ("CPU", f"{server_details.get('cpu', '-')} Cores"),
            ("RAM", f"{server_details.get('ram', '-')} GB"),
            ("Storage", f"{server_details.get('storage', '-')} TB"),
        ]
        # Header row
        for i, h in enumerate(headers):
            cell = tbl2.cell(0, i)
            cell.text = h
            _set_cell_background(cell, '1A6A9A')
            cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            cell.paragraphs[0].runs[0].bold = True
        # Data rows
        for r_idx, (label, val) in enumerate(rows_data):
            tbl2.cell(r_idx + 1, 0).text = label
            tbl2.cell(r_idx + 1, 1).text = val
        doc.add_paragraph()

    # --- AI-Generated TOR Content (appended) ---
    tor_content = tor_data.get('tor_content')
    if tor_content:
        import re
        doc.add_page_break()
        _add_heading(doc, "ภาคผนวก: เนื้อหา TOR ที่สร้างโดย AI", level=1)
        
        # Clean HTML tags for readability
        clean_content = re.sub(r'</?(div|h\d|p|li)[^>]*>', '\n', tor_content)
        clean_content = re.sub(r'<[^>]+>', ' ', clean_content)
        clean_content = re.sub(r'\n\s*\n', '\n', clean_content)
        
        # Split by line and add each line as a paragraph
        for line in clean_content.split('\n'):
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith('###'):
                p = doc.add_heading(stripped.lstrip('#').strip(), level=3)
            elif stripped.startswith('##'):
                p = doc.add_heading(stripped.lstrip('#').strip(), level=2)
            elif stripped.startswith('#'):
                p = doc.add_heading(stripped.lstrip('#').strip(), level=1)
            elif stripped.startswith('**') and stripped.endswith('**'):
                p = doc.add_paragraph()
                run = p.add_run(stripped.strip('*'))
                run.bold = True
            elif stripped.startswith('- ') or stripped.startswith('* '):
                p = doc.add_paragraph(stripped[2:], style='List Bullet')
            else:
                doc.add_paragraph(stripped)


    # --- Footer ---
    doc.add_paragraph()
    footer_para = doc.add_paragraph()
    footer_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer_run = footer_para.add_run("สร้างโดย Smart TOR Generator | AI Agents Capstone Project")
    footer_run.font.size = Pt(9)
    footer_run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
    footer_run.italic = True

    # Save to bytes buffer
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()
