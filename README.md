# 📝 Smart TOR Generator

ระบบอัจฉริยะสำหรับสร้างเอกสารข้อกำหนดขอบเขตงาน **(Terms of Reference — TOR)** อัตโนมัติ โดยอาศัย AI Agent พร้อมระบบ **Human-in-the-loop** และกระบวนการอนุมัติระดับองค์กร

---

## ✨ ฟีเจอร์หลัก

| ฟีเจอร์ | รายละเอียด |
|---|---|
| 🤖 **Smart Agent Routing** | วิเคราะห์งบประมาณและเงื่อนไขอัตโนมัติ แล้วเลือก Agent Skill ที่เหมาะสม |
| 🧑‍💼 **Human-in-the-loop** | หยุดรอการตัดสินใจจากผู้ใช้สำหรับงบ 500k–1M |
| 👑 **Board Approval** | จำลองกระบวนการอนุมัติจากผู้บริหารสำหรับงบ >1M หรือมี Server |
| 📊 **Resource Analysis** | คำนวณทีมงานที่ต้องใช้ แจ้งเตือนเมื่อทรัพยากรไม่เพียงพอ |
| 📅 **Project Plan** | สร้าง Gantt Chart & Milestones อัตโนมัติ |
| 🔗 **Google Sheets Export** | ส่งออกแผนงานไปยัง Google Sheets จริงๆ ด้วย Service Account |
| 📄 **Word Export (.docx)** | ดาวน์โหลด TOR เป็นไฟล์ Word สวยงาม ครบ 7 หัวข้อ |
| 🔒 **Data Masking** | ปกปิดตัวเลขงบประมาณในเอกสารด้วย Regex |
| 🛠️ **MCP Server** | FastMCP Tools สำหรับดึงราคากลางและตรวจสอบ Blacklist Vendor |

---

## 🏗️ โครงสร้างโปรเจกต์

```
smart-tor-generator/
├── .agents/
│   └── skills/
│       ├── tor-skill-500k/SKILL.md          # Fast Track (งบ ≤ 500k)
│       ├── tor-skill-1m/SKILL.md            # Standard (งบ 500k–1M)
│       └── tor-skill-enterprise-server/SKILL.md  # Enterprise (งบ >1M / มี Server)
├── app/
│   ├── agent.py              # Smart Routing Logic + AI TOR Generation
│   ├── database.py           # SQLite CRUD (init, save, update, delete)
│   ├── docx_generator.py     # Word (.docx) Export
│   ├── project_plan.py       # Gantt / Milestone Generator
│   ├── resource_engine.py    # Team Pool Calculation & Warnings
│   ├── security.py           # Data Masking & Vendor Blacklist
│   └── sheets_integration.py # Google Sheets Real API Integration
├── database/
│   ├── history.db            # SQLite Database
│   ├── team_pool.json        # จำลอง Team Resource Pool
│   └── tor_templates.json    # TOR Structure Templates
├── tests/
│   ├── test_routing.py           # Unit: Agent skill routing
│   ├── test_resource_engine.py   # Unit: Resource calculation
│   ├── test_security.py          # Unit: Data masking
│   └── test_agent_workflow.py    # Integration: Full workflow
├── mcp_server.py             # FastMCP Server (Reference Pricing + Blacklist)
├── main.py                   # Streamlit Web App (Dashboard + Form)
├── service_account.json      # ← วางไฟล์ Google Cloud Credentials ที่นี่ (ไม่ Commit!)
├── .env                      # ← GEMINI_API_KEY
├── .env.example              # ตัวอย่าง Environment Variables
└── pyproject.toml
```

---

## 🚀 วิธีติดตั้งและรัน

### ข้อกำหนดเบื้องต้น
- Python 3.10+
- pip

### ขั้นตอน

**1. ติดตั้ง Dependencies:**
```bash
pip install streamlit pandas google-genai python-dotenv python-docx gspread
```

**2. ตั้งค่า Environment Variable:**
```bash
# สร้างไฟล์ .env
echo GEMINI_API_KEY=your_key_here > .env
```

**3. (Optional) ตั้งค่า Google Sheets:**
- ทำตามขั้นตอนใน [วิธีตั้งค่า Google Sheets](#google-sheets-setup)
- วางไฟล์ credentials ไว้ที่ `service_account.json`

**4. รันแอปพลิเคชัน:**
```bash
streamlit run main.py
```
จากนั้นเปิดเบราว์เซอร์ที่ `http://localhost:8501`

---

## 🧪 รัน Automated Tests

```bash
pip install pytest
pytest tests/ -v
```

ผลลัพธ์ที่คาดหวัง:
```
tests/test_routing.py::test_determine_skill_500k           PASSED
tests/test_routing.py::test_determine_skill_1m             PASSED
tests/test_routing.py::test_determine_skill_enterprise_*   PASSED
tests/test_resource_engine.py::*                           PASSED
tests/test_security.py::*                                  PASSED
tests/test_agent_workflow.py::*                            PASSED
```

---

## 🔀 Smart Routing Logic

```
งบประมาณ ≤ 500,000 บาท  →  tor-skill-500k  →  สร้าง TOR อัตโนมัติทันที
งบประมาณ 500k–1M บาท   →  tor-skill-1m    →  รอ Human Decision ก่อน
งบประมาณ > 1M บาท
หรือมีจัดซื้อ Server   →  tor-skill-enterprise-server  →  รอ Board Approval ก่อน
```

---

## 🔗 Google Sheets Setup

1. เข้า [console.cloud.google.com](https://console.cloud.google.com) → สร้าง Project
2. **APIs & Services > Library** → Enable **Google Sheets API** + **Google Drive API**
3. **Credentials > Create Credentials > Service Account** → สร้าง Key แบบ JSON → ดาวน์โหลด
4. นำไฟล์ JSON มาวางในโฟลเดอร์โปรเจกต์ ตั้งชื่อ `service_account.json`
5. Restart Streamlit → ระบบจะตรวจพบและเชื่อมต่ออัตโนมัติ

---

## 🛠️ MCP Server (Reference Tools)

```bash
# รัน MCP Server แยก
python mcp_server.py
```

**Tools ที่มีให้:**
- `query_reference_price(hardware_type, specifications)` — ดึงราคากลางอ้างอิง
- `check_vendor_blacklist(vendor_name, tax_id)` — ตรวจสอบรายชื่อ Vendor ต้องห้าม

---

## 📋 Demo Scenarios

| Demo | งบประมาณ | มี Server | ผลที่คาดหวัง |
|---|---|---|---|
| **Fast Track** | 400,000 บาท | ❌ | TOR สร้างทันที |
| **Human Decision** | 800,000 บาท | ❌ | หยุดรอผู้ใช้เลือก |
| **Board Approval** | 1,500,000 บาท | ❌ | รอนุมัติจากบอร์ด |
| **Enterprise + Server** | ใดก็ได้ | ✅ | Board Approval + Infra Engineer |

---

## 🏆 Created for

**AI Agents: Intensive Vibe Coding Capstone Project**
หมวด: *Agents for Business*
