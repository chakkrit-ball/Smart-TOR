"""
sheets_integration.py
Real Google Sheets integration using gspread + Service Account.
Falls back gracefully if service_account.json is not configured yet.
"""
import csv
import io
import os
import json
from datetime import datetime

try:
    from googleapiclient.discovery import build as _gdrive_build
    _DRIVE_API_AVAILABLE = True
except ImportError:
    _DRIVE_API_AVAILABLE = False

# Path to service account credentials file
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVICE_ACCOUNT_FILE = os.path.join(_BASE_DIR, "service_account.json")


# ─────────────────────────────────────────────
# Status helpers
# ─────────────────────────────────────────────

def is_configured() -> bool:
    """Return True if service_account.json exists and is valid JSON."""
    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        return False
    try:
        with open(SERVICE_ACCOUNT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return "client_email" in data
    except Exception:
        return False


def get_service_account_email() -> str | None:
    """Return the service account email for display purposes."""
    if not is_configured():
        return None
    try:
        with open(SERVICE_ACCOUNT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("client_email")
    except Exception:
        return None


# ─────────────────────────────────────────────
# Real Google Sheets export
# ─────────────────────────────────────────────

def export_to_google_sheets(tor_data: dict, milestones: list, resource_team: dict) -> dict:
    """
    Creates a new Google Spreadsheet named 'TOR - <project_name>' and
    writes 3 sheets:
      - Sheet 1: Project Overview
      - Sheet 2: Milestones / Gantt Plan
      - Sheet 3: Resource Team
    Returns: { "success": bool, "url": str, "spreadsheet_id": str, "error": str }
    """
    if not is_configured():
        return {
            "success": False,
            "url": None,
            "spreadsheet_id": None,
            "error": "ไม่พบไฟล์ service_account.json กรุณาตั้งค่า Google Cloud ก่อน"
        }

    try:
        import gspread
        from google.oauth2.service_account import Credentials

        SCOPES = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]

        creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
        gc = gspread.authorize(creds)

        # ── Load existing Spreadsheet ID (TOR-1) ─────────────────────
        # Strategy: NEVER create a new file (SA quota is full).
        # Instead, open the existing TOR-1 spreadsheet and ADD a new sheet tab.
        spreadsheet_title = f"TOR - {tor_data.get('project_name', 'โครงการ')}"
        now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
        now_tab  = datetime.now().strftime("%d%m%y-%H%M")

        existing_id = None
        existing_id_file = os.path.join(_BASE_DIR, "spreadsheet_id.txt")
        if os.path.exists(existing_id_file):
            with open(existing_id_file, "r", encoding="utf-8") as f:
                existing_id = f.read().strip()

        if not existing_id:
            return {
                "success": False,
                "url": None,
                "spreadsheet_id": None,
                "error": "ไม่พบ spreadsheet_id.txt กรุณาสร้างไฟล์และระบุ ID ของ Google Spreadsheet ที่ต้องการใช้"
            }

        # Open existing spreadsheet — no quota consumed
        sh = gc.open_by_key(existing_id)

        # ── Create tab prefix from project name (max 20 chars) ─────────
        proj_short = tor_data.get("project_name", "โครงการ")[:20]
        tab_overview   = f"📋 {proj_short} [{now_tab}]"
        tab_milestones = f"📅 Milestones [{now_tab}]"
        tab_team       = f"👥 ทีมงาน [{now_tab}]"

        # ── Sheet: Project Overview ─────────────────────────────────
        ws1 = sh.add_worksheet(title=tab_overview, rows=50, cols=5)

        budget_fmt = f"{tor_data.get('budget', 0):,.2f}"

        overview_data = [
            ["📋 ข้อมูลโครงการ - Smart TOR Generator", ""],
            ["สร้างเมื่อ", now_str],
            ["", ""],
            ["หัวข้อ", "รายละเอียด"],
            ["ชื่อโครงการ", tor_data.get("project_name", "")],
            ["หลักการและเหตุผล", tor_data.get("background", "")],
            ["วัตถุประสงค์", tor_data.get("objectives", "")],
            ["ขอบเขตของงาน", tor_data.get("scope", "")],
            ["ผลที่คาดว่าจะได้รับ", tor_data.get("expected_outcomes", "") or tor_data.get("deliverables", "")],
            ["งบประมาณ (บาท)", budget_fmt],
            ["ระยะเวลาดำเนินงาน", tor_data.get("timeline", "")],
            ["มีการจัดซื้อ Server", "ใช่" if tor_data.get("has_server") else "ไม่มี"],
            ["สถานะ", tor_data.get("status", "")],
        ]

        # Add server details if applicable
        if tor_data.get("has_server"):
            sd = tor_data.get("server_details", {}) or {}
            overview_data += [
                ["", ""],
                ["⚙️ รายละเอียด Server", ""],
                ["จำนวนเครื่อง", str(sd.get("qty", "-"))],
                ["CPU (Cores)", str(sd.get("cpu", "-"))],
                ["RAM (GB)", str(sd.get("ram", "-"))],
                ["Storage (TB)", str(sd.get("storage", "-"))],
            ]

        ws1.update("A1", overview_data)
        ws1.format("A1:B1", {
            "textFormat": {"bold": True, "fontSize": 14},
            "backgroundColor": {"red": 0.09, "green": 0.25, "blue": 0.37}
        })
        ws1.format("A4:B4", {
            "textFormat": {"bold": True},
            "backgroundColor": {"red": 0.10, "green": 0.42, "blue": 0.60}
        })
        ws1.columns_auto_resize(0, 1)

        # ── Sheet: Milestones ───────────────────────────────────────
        ws2 = sh.add_worksheet(title=tab_milestones, rows=50, cols=10)

        milestone_rows = [["#", "ขั้นตอนการดำเนินงาน", "ระยะเวลาโดยประมาณ"]]
        for i, m in enumerate(milestones, start=1):
            milestone_rows.append([str(i), m.get("step", ""), m.get("duration", "")])

        ws2.update("A1", milestone_rows)
        ws2.format("A1:C1", {
            "textFormat": {"bold": True},
            "backgroundColor": {"red": 0.10, "green": 0.42, "blue": 0.60}
        })
        ws2.columns_auto_resize(0, 2)

        # ── Sheet: Resource Team ────────────────────────────────────
        ws3 = sh.add_worksheet(title=tab_team, rows=30, cols=5)

        team_rows = [["ตำแหน่ง", "จำนวนที่ต้องการ (คน)"]]
        for role, count in resource_team.items():
            team_rows.append([role, str(count)])

        ws3.update("A1", team_rows)
        ws3.format("A1:B1", {
            "textFormat": {"bold": True},
            "backgroundColor": {"red": 0.10, "green": 0.42, "blue": 0.60}
        })
        ws3.columns_auto_resize(0, 1)

        # ── Return URL pointing to first new tab ─────────────────────
        # gid of ws1 for direct link
        spreadsheet_url = (
            f"https://docs.google.com/spreadsheets/d/{sh.id}"
            f"/edit#gid={ws1.id}"
        )

        return {
            "success": True,
            "url": spreadsheet_url,
            "spreadsheet_id": sh.id,
            "error": None
        }

    except ImportError:
        return {
            "success": False,
            "url": None,
            "spreadsheet_id": None,
            "error": "ไม่พบ Library gspread กรุณารัน: pip install gspread"
        }
    except Exception as e:
        return {
            "success": False,
            "url": None,
            "spreadsheet_id": None,
            "error": f"เกิดข้อผิดพลาด: {str(e)}"
        }


# ─────────────────────────────────────────────
# Fallback: TSV export for manual paste
# ─────────────────────────────────────────────

def generate_csv_export(tor_data: dict, milestones: list) -> str:
    """
    Generates a Tab-Separated-Values string.
    When pasted into Google Sheets, data splits into columns automatically.
    Used as fallback when service_account.json is not configured.
    """
    output = io.StringIO()
    writer = csv.writer(output, delimiter="\t")

    writer.writerow(["📋 ข้อมูลโครงการ"])
    writer.writerow(["ชื่อโครงการ",        tor_data.get("project_name", "")])
    writer.writerow(["หลักการและเหตุผล",    tor_data.get("background", "")])
    writer.writerow(["วัตถุประสงค์",         tor_data.get("objectives", "")])
    writer.writerow(["ขอบเขตของงาน",        tor_data.get("scope", "")])
    writer.writerow(["ผลที่คาดว่าจะได้รับ", tor_data.get("expected_outcomes", "") or tor_data.get("deliverables", "")])
    writer.writerow(["งบประมาณ (บาท)",       f"{tor_data.get('budget', 0):,.2f}"])
    writer.writerow(["ระยะเวลาดำเนินงาน",   tor_data.get("timeline", "")])
    writer.writerow(["มี Server",           "ใช่" if tor_data.get("has_server") else "ไม่มี"])
    writer.writerow(["สถานะ",              tor_data.get("status", "")])
    writer.writerow([])

    writer.writerow(["📅 Milestones"])
    writer.writerow(["#", "ขั้นตอน", "ระยะเวลา"])
    for i, m in enumerate(milestones, start=1):
        writer.writerow([str(i), m.get("step", ""), m.get("duration", "")])

    return output.getvalue()
