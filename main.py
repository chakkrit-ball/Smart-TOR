import streamlit as st
import pandas as pd
import json
from app.database import (
    init_db, save_tor_request, get_all_tor_history,
    update_tor_status, update_tor_request, delete_tor
)

# ─────────────────────────────────────────────
# Initialise
# ─────────────────────────────────────────────
init_db()

st.set_page_config(
    page_title="Smart TOR Generator",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ─────────────────────────────────────────────
# Minimal custom CSS for nicer look
# ─────────────────────────────────────────────
st.markdown("""
<style>
    [data-testid="stAppViewContainer"] { background: #F7F9FC; }
    .main-header {
        background: linear-gradient(135deg, #173F5F 0%, #1A6A9A 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
    }
    .main-header h1 { color: white !important; margin: 0; font-size: 2rem; }
    .main-header p  { color: #C8E6F7 !important; margin: 0; }
    .card {
        background: white;
        border-radius: 10px;
        padding: 1.2rem 1.5rem;
        margin-bottom: 1rem;
        border-left: 5px solid #1A6A9A;
        box-shadow: 0 2px 8px rgba(0,0,0,0.07);
    }
    .status-badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .badge-complete  { background: #D4EDDA; color: #155724; }
    .badge-pending   { background: #FFF3CD; color: #856404; }
    .badge-board     { background: #F8D7DA; color: #721C24; }
    .badge-auto      { background: #CCE5FF; color: #004085; }
    .section-label   { color: #6C757D; font-size: 0.82rem; text-transform: uppercase; letter-spacing: .05em; margin-bottom: 2px; }
    .section-value   { color: #212529; font-size: 1rem; margin-bottom: 0; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="main-header">
    <h1>📝 Smart TOR Generator</h1>
    <p>ระบบอัจฉริยะสำหรับสร้างเอกสารข้อกำหนดขอบเขตงาน (TOR) อัตโนมัติ</p>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# Helper: routing status
# ─────────────────────────────────────────────
def _calc_status(budget: float, has_server: bool) -> str:
    if has_server or budget > 1_000_000:
        return "รอนุมัติพิเศษจากบอร์ด (Executive Board Approval)"
    elif budget > 500_000:
        return "รอคนตัดสินใจ (Pending Human Decision)"
    else:
        return "กำลังดำเนินการสร้าง (Auto-generating)"

def _status_badge(status: str) -> str:
    if "เสร็จสิ้น" in status:
        cls = "badge-complete"
    elif "รอคนตัดสินใจ" in status:
        cls = "badge-pending"
    elif "รอนุมัติ" in status:
        cls = "badge-board"
    else:
        cls = "badge-auto"
    return f'<span class="status-badge {cls}">{status}</span>'

# ─────────────────────────────────────────────
# Helper: build tor_data from row dict
# ─────────────────────────────────────────────
def _row_to_tor_data(row: dict) -> dict:
    d = dict(row)
    if isinstance(d.get('server_details'), str):
        try:
            d['server_details'] = json.loads(d['server_details'])
        except Exception:
            d['server_details'] = {}
    if d.get('server_details') is None:
        d['server_details'] = {}
    return d

import os as _os

_BASE_DIR_MAIN = _os.path.dirname(_os.path.abspath(__file__))
_SPREADSHEET_ID_FILE = _os.path.join(_BASE_DIR_MAIN, "spreadsheet_id.txt")

def _load_spreadsheet_id() -> str:
    """Load saved spreadsheet ID from file."""
    if _os.path.exists(_SPREADSHEET_ID_FILE):
        with open(_SPREADSHEET_ID_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    return ""

def _save_spreadsheet_id(sid: str):
    """Save spreadsheet ID to file."""
    with open(_SPREADSHEET_ID_FILE, "w", encoding="utf-8") as f:
        f.write(sid.strip())

def _parse_spreadsheet_id(url_or_id: str) -> str:
    """Extract spreadsheet ID from URL or return raw ID."""
    import re
    url_or_id = url_or_id.strip()
    # Match full Google Sheets URL pattern
    m = re.search(r"/spreadsheets/d/([a-zA-Z0-9_-]+)", url_or_id)
    if m:
        return m.group(1)
    return url_or_id  # assume it's already an ID

# ─────────────────────────────────────────────
# TABS
# ─────────────────────────────────────────────
tab_create, tab_history, tab_settings = st.tabs([
    "➕ สร้าง TOR ใหม่",
    "📊 Dashboard & ประวัติโครงการ",
    "⚙️ ตั้งค่า"
])

# ══════════════════════════════════════════════
# TAB 1 – CREATE NEW TOR
# ══════════════════════════════════════════════
with tab_create:
    st.subheader("กรอกข้อมูลโครงการ")

    with st.form("tor_form", clear_on_submit=False):
        col1, col2 = st.columns(2)

        with col1:
            project_name    = st.text_input("ชื่อโครงการ (Project Name) *")
            budget          = st.number_input("งบประมาณ (บาท) *", min_value=0.0, step=1000.0, format="%.2f")
            timeline        = st.text_input("ระยะเวลาดำเนินงาน (เช่น 3 เดือน)")
            background      = st.text_area("หลักการและเหตุผล", height=120)

        with col2:
            objectives       = st.text_area("วัตถุประสงค์", height=100)
            scope            = st.text_area("ขอบเขตของงาน (Scope of Work)", height=100)
            deliverables     = st.text_area("ผลส่งมอบ (Deliverables)", height=80)
            expected_outcomes = st.text_area("ผลที่คาดว่าจะได้รับ", height=80)

        st.markdown("---")
        has_server = st.checkbox("💻 มีการจัดซื้อเครื่อง Server")

        server_cpu = server_ram = server_storage = server_qty = None
        if has_server:
            st.info("ระบุรายละเอียด Server เพื่อคำนวณสเปคและงบประมาณ")
            sc1, sc2, sc3, sc4 = st.columns(4)
            server_qty     = sc1.number_input("จำนวน (เครื่อง)", min_value=1, step=1, value=1)
            server_cpu     = sc2.text_input("CPU (Cores)")
            server_ram     = sc3.text_input("RAM (GB)")
            server_storage = sc4.text_input("Storage (TB)")

        submitted = st.form_submit_button("🚀 สร้าง TOR", type="primary", use_container_width=True)

        if submitted:
            if not project_name.strip() or budget <= 0:
                st.error("กรุณากรอก **ชื่อโครงการ** และ **งบประมาณ** ให้ครบถ้วน")
            else:
                status = _calc_status(budget, has_server)
                tor_data = {
                    "project_name":     project_name.strip(),
                    "background":       background,
                    "objectives":       objectives,
                    "scope":            scope,
                    "budget":           budget,
                    "deliverables":     deliverables,
                    "expected_outcomes": expected_outcomes,
                    "timeline":         timeline,
                    "has_server":       has_server,
                    "server_details": {
                        "qty":     server_qty,
                        "cpu":     server_cpu,
                        "ram":     server_ram,
                        "storage": server_storage
                    } if has_server else {},
                    "status": status
                }

                tor_id = save_tor_request(tor_data)
                st.success(f"✅ บันทึกสำเร็จ! หมายเลขงาน: **#{tor_id}** | สถานะ: {status}")

                if status == "กำลังดำเนินการสร้าง (Auto-generating)":
                    with st.spinner("🤖 AI กำลังสร้างร่างเอกสาร TOR..."):
                        from app.agent import generate_tor
                        from app.security import mask_sensitive_budget
                        tor_content = mask_sensitive_budget(generate_tor(tor_data))
                        update_tor_status(tor_id, "เสร็จสิ้น (Completed)", tor_content)
                    st.success("สร้างร่างเอกสาร TOR เสร็จสมบูรณ์แล้ว! ไปที่แท็บ 'Dashboard & ประวัติโครงการ' เพื่อดูผลลัพธ์")
                else:
                    st.info("📋 โปรเจกต์นี้ต้องการการอนุมัติก่อน กรุณาไปที่แท็บ **Dashboard & ประวัติโครงการ**")

# ══════════════════════════════════════════════
# TAB 2 – DASHBOARD & HISTORY
# ══════════════════════════════════════════════
with tab_history:
    history = get_all_tor_history()

    if not history:
        st.info("ยังไม่มีประวัติการสร้าง TOR กรุณาสร้างโครงการใหม่ที่แท็บ ➕")
    else:
        # ── Summary Stats ──────────────────────────────────────
        total   = len(history)
        done    = sum(1 for r in history if "เสร็จสิ้น" in (r.get('status') or ''))
        pending = sum(1 for r in history if "รอ" in (r.get('status') or ''))

        m1, m2, m3 = st.columns(3)
        m1.metric("📁 โครงการทั้งหมด", total)
        m2.metric("✅ เสร็จสิ้น", done)
        m3.metric("⏳ รอดำเนินการ", pending)

        st.markdown("---")

        # ── Project List ────────────────────────────────────────
        st.subheader("📋 รายการโครงการ")

        df = pd.DataFrame(history)[['id', 'project_name', 'budget', 'has_server', 'status', 'created_at']]
        df.columns = ['#', 'ชื่อโครงการ', 'งบประมาณ (฿)', 'มี Server', 'สถานะ', 'วันที่สร้าง']
        df['งบประมาณ (฿)'] = df['งบประมาณ (฿)'].apply(lambda x: f"{x:,.2f}")
        df['มี Server']    = df['มี Server'].apply(lambda x: "✅" if x else "—")

        def _color_status(val):
            if "เสร็จสิ้น" in val:   return 'background-color:#D4EDDA; color:#155724'
            if "รอคนตัดสินใจ" in val: return 'background-color:#FFF3CD; color:#856404'
            if "รอนุมัติ" in val:     return 'background-color:#F8D7DA; color:#721C24'
            return 'background-color:#CCE5FF; color:#004085'

        st.dataframe(
            df.style.map(_color_status, subset=['สถานะ']),
            use_container_width=True,
            hide_index=True
        )

        st.markdown("---")

        # ── Project Detail Panel ────────────────────────────────
        st.subheader("🔍 รายละเอียดโครงการ")

        options = {f"#{r['id']}  {r['project_name']}": r for r in history}
        selected_key = st.selectbox("เลือกโครงการ:", list(options.keys()))

        if selected_key:
            row      = options[selected_key]
            tor_data = _row_to_tor_data(row)
            pid      = row['id']

            # ── Action Buttons (Edit / Delete) ──────────────────
            btn_edit_col, btn_del_col, _ = st.columns([1, 1, 5])

            if btn_edit_col.button("✏️ แก้ไขโครงการ", key=f"edit_btn_{pid}"):
                st.session_state[f"editing_{pid}"] = True

            if btn_del_col.button("🗑️ ลบโครงการ", key=f"del_btn_{pid}", type="secondary"):
                st.session_state[f"confirm_del_{pid}"] = True

            # Confirm delete dialog
            if st.session_state.get(f"confirm_del_{pid}"):
                st.warning(f"⚠️ คุณแน่ใจที่จะลบโครงการ **{row['project_name']}** ใช่หรือไม่? การกระทำนี้ไม่สามารถยกเลิกได้")
                dc1, dc2, _ = st.columns([1, 1, 5])
                if dc1.button("✅ ยืนยันลบ", key=f"confirm_yes_{pid}"):
                    delete_tor(pid)
                    st.success("ลบโครงการสำเร็จ!")
                    for key in list(st.session_state.keys()):
                        if str(pid) in key:
                            del st.session_state[key]
                    st.rerun()
                if dc2.button("❌ ยกเลิก", key=f"confirm_no_{pid}"):
                    st.session_state[f"confirm_del_{pid}"] = False

            # ── Edit Form ───────────────────────────────────────
            if st.session_state.get(f"editing_{pid}"):
                st.markdown("#### ✏️ แก้ไขข้อมูลโครงการ")
                with st.form(f"edit_form_{pid}"):
                    ec1, ec2 = st.columns(2)
                    with ec1:
                        e_name    = st.text_input("ชื่อโครงการ", value=row.get('project_name', ''))
                        e_budget  = st.number_input("งบประมาณ (บาท)", value=float(row.get('budget', 0)), min_value=0.0, step=1000.0)
                        e_timeline = st.text_input("ระยะเวลาดำเนินงาน", value=row.get('timeline', ''))
                        e_background = st.text_area("หลักการและเหตุผล", value=row.get('background', ''), height=110)
                    with ec2:
                        e_objectives = st.text_area("วัตถุประสงค์", value=row.get('objectives', ''), height=90)
                        e_scope      = st.text_area("ขอบเขตของงาน", value=row.get('scope', ''), height=90)
                        e_deliverables = st.text_area("ผลส่งมอบ", value=row.get('deliverables', ''), height=80)
                        e_expected   = st.text_area("ผลที่คาดว่าจะได้รับ", value=row.get('expected_outcomes', ''), height=80)

                    e_has_server = st.checkbox("มีการจัดซื้อเครื่อง Server", value=bool(row.get('has_server', False)))
                    e_server_details = tor_data.get('server_details', {})
                    if e_has_server:
                        es1, es2, es3, es4 = st.columns(4)
                        e_srv_qty = es1.number_input("จำนวน (เครื่อง)", min_value=1, step=1, value=int(e_server_details.get('qty') or 1))
                        e_srv_cpu = es2.text_input("CPU (Cores)", value=e_server_details.get('cpu', ''))
                        e_srv_ram = es3.text_input("RAM (GB)", value=e_server_details.get('ram', ''))
                        e_srv_storage = es4.text_input("Storage (TB)", value=e_server_details.get('storage', ''))
                    else:
                        e_srv_qty = e_srv_cpu = e_srv_ram = e_srv_storage = None

                    es_save, es_cancel = st.columns(2)
                    save_clicked   = es_save.form_submit_button("💾 บันทึกการแก้ไข", type="primary", use_container_width=True)
                    cancel_clicked = es_cancel.form_submit_button("❌ ยกเลิก", use_container_width=True)

                    if save_clicked:
                        new_status = _calc_status(e_budget, e_has_server)
                        updated_data = {
                            "project_name":     e_name.strip(),
                            "background":       e_background,
                            "objectives":       e_objectives,
                            "scope":            e_scope,
                            "budget":           e_budget,
                            "deliverables":     e_deliverables,
                            "expected_outcomes": e_expected,
                            "timeline":         e_timeline,
                            "has_server":       e_has_server,
                            "server_details": {
                                "qty": e_srv_qty, "cpu": e_srv_cpu,
                                "ram": e_srv_ram, "storage": e_srv_storage
                            } if e_has_server else {},
                            "status": new_status,
                        }
                        update_tor_request(pid, updated_data)
                        st.success("💾 บันทึกการแก้ไขเรียบร้อย! ระบบจะรีเซ็ต TOR เดิมให้สร้างใหม่ตามข้อมูลที่อัปเดต")
                        st.session_state[f"editing_{pid}"] = False
                        st.rerun()

                    if cancel_clicked:
                        st.session_state[f"editing_{pid}"] = False
                        st.rerun()

            else:
                # ── Detail Info Card ─────────────────────────────
                st.markdown(f"""
                <div class="card">
                    <p class="section-label">ชื่อโครงการ</p>
                    <p class="section-value" style="font-size:1.2rem; font-weight:700;">{row.get('project_name','')}</p>
                    <p class="section-label" style="margin-top:8px">สถานะ</p>
                    {_status_badge(row.get('status',''))}
                </div>
                """, unsafe_allow_html=True)

                d1, d2, d3 = st.columns(3)
                d1.markdown(f"**💰 งบประมาณ**<br><span style='font-size:1.1rem'>{row.get('budget',0):,.2f} บาท</span>", unsafe_allow_html=True)
                d2.markdown(f"**📅 ระยะเวลา**<br><span style='font-size:1.1rem'>{row.get('timeline','-')}</span>", unsafe_allow_html=True)
                d3.markdown(f"**💻 มี Server**<br><span style='font-size:1.1rem'>{'✅ มี' if row.get('has_server') else '—'}</span>", unsafe_allow_html=True)

                st.markdown("---")
                fd1, fd2 = st.columns(2)
                fd1.markdown(f"**📌 หลักการและเหตุผล**\n\n{row.get('background','—') or '—'}")
                fd2.markdown(f"**🎯 วัตถุประสงค์**\n\n{row.get('objectives','—') or '—'}")

                fd3, fd4 = st.columns(2)
                fd3.markdown(f"**📐 ขอบเขตของงาน**\n\n{row.get('scope','—') or '—'}")
                fd4.markdown(f"**🏆 ผลที่คาดว่าจะได้รับ**\n\n{row.get('expected_outcomes','—') or row.get('deliverables','—') or '—'}")

                if row.get('has_server'):
                    sd = tor_data.get('server_details', {})
                    st.markdown("**⚙️ รายละเอียด Server**")
                    sv1, sv2, sv3, sv4 = st.columns(4)
                    sv1.metric("จำนวน", f"{sd.get('qty','-')} เครื่อง")
                    sv2.metric("CPU", f"{sd.get('cpu','-')} Cores")
                    sv3.metric("RAM", f"{sd.get('ram','-')} GB")
                    sv4.metric("Storage", f"{sd.get('storage','-')} TB")

                st.markdown("---")

                # ── Resource Analysis & Plan ──────────────────────
                with st.expander("📊 วิเคราะห์ทรัพยากร & แผนงาน", expanded=False):
                    from app.resource_engine import analyze_resources
                    from app.project_plan import generate_gantt_milestones
                    from app.sheets_integration import (
                        is_configured, get_service_account_email,
                        export_to_google_sheets, generate_csv_export
                    )

                    res = analyze_resources(tor_data)
                    if not res['is_safe']:
                        for w in res['warnings']:
                            st.warning(w)

                    rc1, rc2 = st.columns(2)
                    with rc1:
                        st.write("**ทีมงานที่ต้องการ:**")
                        st.json(res['required_team'])
                    with rc2:
                        st.write("**Milestones:**")
                        milestones = generate_gantt_milestones(tor_data['budget'], bool(tor_data.get('has_server')))
                        st.table(milestones)

                    # ── Real Google Sheets Export ─────────────────
                    st.markdown("---")
                    st.markdown("#### 🔗 ส่งออกไปยัง Google Sheets")

                    if is_configured():
                        sa_email = get_service_account_email()
                        st.success(f"✅ เชื่อมต่อแล้ว — Service Account: `{sa_email}`")

                        if st.button("📤 สร้าง Google Spreadsheet ทันที", key=f"export_sheets_{pid}", type="primary", use_container_width=True):
                            with st.spinner("กำลังสร้าง Spreadsheet และเขียนข้อมูล..."):
                                milestones = generate_gantt_milestones(tor_data['budget'], bool(tor_data.get('has_server')))
                                result = export_to_google_sheets(tor_data, milestones, res['required_team'])

                            if result['success']:
                                st.success("✅ สร้าง Google Spreadsheet สำเร็จ!")
                                st.markdown(f"""
                                <a href="{result['url']}" target="_blank" style="
                                    display:inline-block; padding:10px 20px;
                                    background:#1A6A9A; color:white; border-radius:8px;
                                    text-decoration:none; font-weight:600; font-size:1rem;">
                                    🔗 เปิด Google Spreadsheet
                                </a>
                                """, unsafe_allow_html=True)
                                st.code(result['url'], language="text")
                            else:
                                st.error(f"❌ เกิดข้อผิดพลาด: {result['error']}")

                    else:
                        st.warning("⚠️ ยังไม่ได้ตั้งค่า Google Sheets — กรุณาทำตามขั้นตอนด้านล่างก่อน")

                        with st.expander("📖 วิธีตั้งค่า Google Sheets (คลิกเพื่อดูขั้นตอน)", expanded=True):
                            st.markdown("""
**ขั้นตอนที่ 1:** ไปที่ [console.cloud.google.com](https://console.cloud.google.com) → สร้าง Project ใหม่

**ขั้นตอนที่ 2:** เปิด APIs ทั้ง 2 ตัว:
- **APIs & Services > Library** → ค้นหา "Google Sheets API" → Enable
- ค้นหา "Google Drive API" → Enable

**ขั้นตอนที่ 3:** สร้าง Service Account:
- **APIs & Services > Credentials** → Create Credentials → Service Account
- ตั้งชื่อ → Create → แท็บ **Keys** → Add Key → Create new key → **JSON**
- ไฟล์ `.json` จะดาวน์โหลดอัตโนมัติ

**ขั้นตอนที่ 4:** นำไฟล์ `.json` มาวางในโฟลเดอร์โปรเจกต์และเปลี่ยนชื่อเป็น:
```
service_account.json
```

**ขั้นตอนที่ 5:** Restart Streamlit — ระบบจะเชื่อมต่อได้ทันที!
""")

                        st.markdown("**📋 ใช้แบบ Copy-Paste แทนได้ (ไม่ต้องตั้งค่า):**")
                        milestones_fb = generate_gantt_milestones(tor_data['budget'], bool(tor_data.get('has_server')))
                        csv_data = generate_csv_export(tor_data, milestones_fb)
                        st.code(csv_data, language='text')
                        st.info("💡 คัดลอกข้อความด้านบนแล้ว Paste ใน Google Sheets — ข้อมูลจะแยกคอลัมน์อัตโนมัติ")

                    # ── Excel Export (แผนการดำเนินงาน) ──────────────
                    st.markdown("---")
                    st.markdown("#### 📥 ดาวน์โหลดแผนการดำเนินงาน (Excel)")
                    st.caption("สร้างไฟล์ Excel 3 Sheet: ข้อมูลโครงการ · แผน Milestones + Gantt · ทีมงาน")
                    try:
                        from app.excel_export import generate_excel_export, generate_excel_filename
                        _ms_for_xl = generate_gantt_milestones(tor_data['budget'], bool(tor_data.get('has_server')))
                        _xl_bytes = generate_excel_export(
                            tor_data=tor_data,
                            milestones=_ms_for_xl,
                            resource_team=res['required_team'],
                            resource_warnings=res['warnings']
                        )
                        st.download_button(
                            label="📊 ดาวน์โหลดแผนงาน Excel (.xlsx)",
                            data=_xl_bytes,
                            file_name=generate_excel_filename(tor_data),
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            key=f"dl_plan_xl_{pid}",
                            use_container_width=True,
                            type="primary"
                        )
                    except ImportError:
                        st.error("❌ ไม่พบ `openpyxl` — กรุณาติดตั้งด้วย: `pip install openpyxl`")
                    except Exception as _xl_err:
                        st.error(f"❌ สร้างไฟล์ Excel ไม่สำเร็จ: {_xl_err}")


                # ── TOR Content + Approval Buttons ───────────────
                if row.get('tor_content'):
                    with st.expander("📝 เนื้อหา TOR ที่สร้างโดย AI", expanded=True):
                        st.markdown(row['tor_content'], unsafe_allow_html=True)

                    st.markdown("**⬇️ ดาวน์โหลดเอกสาร:**")
                    dl1, dl2, dl3 = st.columns(3)

                    dl1.download_button(
                        label="📥 ดาวน์โหลดเป็น Markdown (.md)",
                        data=row['tor_content'],
                        file_name=f"TOR_{pid}_{row.get('project_name','project')}.md",
                        mime="text/markdown",
                        key=f"dl_md_{pid}",
                        use_container_width=True
                    )

                    # Word download
                    try:
                        from app.docx_generator import generate_tor_docx
                        docx_bytes = generate_tor_docx(tor_data)
                        dl2.download_button(
                            label="📄 ดาวน์โหลดเป็น Word (.docx)",
                            data=docx_bytes,
                            file_name=f"TOR_{pid}_{row.get('project_name','project')}.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            key=f"dl_docx_{pid}",
                            use_container_width=True
                        )
                    except ImportError:
                        dl2.error("ติดตั้ง `python-docx` ก่อน: `pip install python-docx`")

                    # Excel Plan download
                    try:
                        from app.excel_export import generate_excel_export, generate_excel_filename
                        from app.resource_engine import analyze_resources
                        from app.project_plan import generate_gantt_milestones
                        _res_xl = analyze_resources(tor_data)
                        _ms_xl  = generate_gantt_milestones(tor_data['budget'], bool(tor_data.get('has_server')))
                        _xl_tor_bytes = generate_excel_export(
                            tor_data=tor_data,
                            milestones=_ms_xl,
                            resource_team=_res_xl['required_team'],
                            resource_warnings=_res_xl['warnings']
                        )
                        dl3.download_button(
                            label="📊 ดาวน์โหลดแผนงาน Excel (.xlsx)",
                            data=_xl_tor_bytes,
                            file_name=generate_excel_filename(tor_data),
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            key=f"dl_xlsx_{pid}",
                            use_container_width=True
                        )
                    except ImportError:
                        dl3.error("ติดตั้ง `openpyxl` ก่อน: `pip install openpyxl`")
                    except Exception as _xl_e:
                        dl3.error(f"Excel: {_xl_e}")

                else:
                    # Approval / Action Buttons
                    st.info(f"📋 สถานะปัจจุบัน: **{row.get('status','')}**")

                    if "รอคนตัดสินใจ" in row.get('status', ''):
                        st.warning("โปรเจกต์นี้มีงบประมาณก้ำกึ่ง (500k–1M) กรุณาเลือกโครงสร้าง TOR")
                        ha, hb = st.columns(2)
                        if ha.button("✅ ใช้มาตรฐาน 1M (เข้มงวด)", key=f"app_1m_{pid}", use_container_width=True):
                            with st.spinner("กำลังสร้าง..."):
                                from app.agent import generate_tor
                                from app.security import mask_sensitive_budget
                                content = mask_sensitive_budget(generate_tor(tor_data))
                                update_tor_status(pid, "เสร็จสิ้น (Completed)", content)
                            st.rerun()
                        if hb.button("⚡ ใช้แบบ 500k (Fast Track)", key=f"app_500k_{pid}", use_container_width=True):
                            with st.spinner("กำลังสร้าง..."):
                                td_mod = tor_data.copy(); td_mod['budget'] = 499_999
                                from app.agent import generate_tor
                                from app.security import mask_sensitive_budget
                                content = mask_sensitive_budget(generate_tor(td_mod))
                                update_tor_status(pid, "เสร็จสิ้น (Completed)", content)
                            st.rerun()

                    elif "รอนุมัติพิเศษจากบอร์ด" in row.get('status', ''):
                        st.error("⚠️ โครงการนี้ต้องได้รับอนุมัติจากบอร์ดบริหารก่อนเริ่มดำเนินการ")
                        if st.button("👑 จำลองการอนุมัติจาก Executive Board", key=f"board_{pid}", use_container_width=True, type="primary"):
                            with st.spinner("Executive Board กำลังพิจารณา..."):
                                from app.agent import generate_tor
                                from app.security import mask_sensitive_budget
                                content = mask_sensitive_budget(generate_tor(tor_data))
                                update_tor_status(pid, "เสร็จสิ้น (Completed)", content)
                            st.rerun()

                    elif "กำลังดำเนินการ" in row.get('status', ''):
                        if st.button("🤖 สร้าง TOR ตอนนี้", key=f"gen_now_{pid}", use_container_width=True, type="primary"):
                            with st.spinner("AI กำลังสร้าง TOR..."):
                                from app.agent import generate_tor
                                from app.security import mask_sensitive_budget
                                content = mask_sensitive_budget(generate_tor(tor_data))
                                update_tor_status(pid, "เสร็จสิ้น (Completed)", content)
                            st.rerun()

# ══════════════════════════════════════════════
# TAB 3 – SETTINGS
# ══════════════════════════════════════════════
with tab_settings:
    st.subheader("⚙️ ตั้งค่าการเชื่อมต่อ Google Sheets")

    # ── Section: Target Spreadsheet ──────────────────────────────
    st.markdown("### 📊 Spreadsheet เป้าหมาย")
    st.markdown(
        "ระบบจะ**เพิ่ม Sheet Tab ใหม่**ใน Spreadsheet ที่คุณกำหนดไว้ "
        "แทนการสร้างไฟล์ใหม่ทุกครั้ง _(เพื่อหลีกเลี่ยงปัญหา quota ของ Service Account)_"
    )

    current_id = _load_spreadsheet_id()
    if current_id:
        st.success(f"✅ ใช้ Spreadsheet ID: `{current_id}`")
        st.markdown(
            f"🔗 [เปิด Spreadsheet นี้](https://docs.google.com/spreadsheets/d/{current_id})",
            unsafe_allow_html=False
        )
    else:
        st.warning("⚠️ ยังไม่ได้ตั้งค่า Spreadsheet — กรุณากรอกด้านล่าง")

    st.markdown("---")

    with st.form("settings_spreadsheet_form"):
        st.markdown("**วาง URL หรือ Spreadsheet ID:**")
        url_input = st.text_input(
            label="Google Sheets URL หรือ ID",
            value=current_id,
            placeholder="https://docs.google.com/spreadsheets/d/xxxx...  หรือ  1Yd9kpTp4Qwr...",
            help="วาง URL เต็มจาก browser หรือเพียงแค่ Spreadsheet ID ก็ได้"
        )
        st.caption(
            "💡 **วิธีหา URL:** เปิด Google Sheets → คัดลอก URL ใน address bar "
            "| ตัวอย่าง ID: `1Yd9kpTp4QwrgDRlEgHgs6vURDaQXXFXfPSNURid6Suw`"
        )

        save_btn = st.form_submit_button("💾 บันทึก", type="primary", use_container_width=True)

        if save_btn:
            if not url_input.strip():
                st.error("กรุณากรอก URL หรือ ID ก่อน")
            else:
                parsed_id = _parse_spreadsheet_id(url_input)
                if len(parsed_id) < 20:
                    st.error(f"❌ ID ดูไม่ถูกต้อง: `{parsed_id}` — กรุณาตรวจสอบ URL อีกครั้ง")
                else:
                    _save_spreadsheet_id(parsed_id)
                    st.success(f"✅ บันทึกสำเร็จ! Spreadsheet ID: `{parsed_id}`")
                    st.info("ระบบจะใช้ Spreadsheet นี้ในการ Export ครั้งถัดไป")
                    st.rerun()

    # ── Section: Service Account Status ──────────────────────────
    st.markdown("---")
    st.markdown("### 🔑 สถานะ Service Account")

    from app.sheets_integration import is_configured, get_service_account_email
    if is_configured():
        sa_email = get_service_account_email()
        st.success(f"✅ Service Account พร้อมใช้งาน")
        st.code(sa_email, language="text")
    else:
        st.error("❌ ไม่พบ `service_account.json` — วางไฟล์ในโฟลเดอร์โปรเจกต์แล้ว Restart Streamlit")

    # ── Section: Quick reference ─────────────────────────────────
    st.markdown("---")
    st.markdown("### 📁 ไฟล์ Config ที่ใช้")
    st.markdown(f"""
| ไฟล์ | หน้าที่ |
|------|---------|
| `service_account.json` | credentials ของ Google Service Account |
| `spreadsheet_id.txt` | ID ของ Spreadsheet เป้าหมาย |
| `folder_id.txt` | (ไม่ใช้แล้ว — ใช้ spreadsheet_id.txt แทน) |
    """)

