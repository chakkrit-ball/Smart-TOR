"""
mcp_server.py — FastMCP Server for Smart TOR Generator
Provides 2 external-facing tools:
  1. query_reference_price  — Reference pricing from government database (simulated)
  2. check_vendor_blacklist — Vendor/contractor blacklist verification (simulated)
"""
from fastmcp import FastMCP

# Initialize the FastMCP server
mcp = FastMCP(
    name="SmartTOR_MCP_Server"
)

# ─────────────────────────────────────────────
# Reference Price Database (Simulated)
# In production, this would connect to MDES or government procurement APIs.
# ─────────────────────────────────────────────
_REFERENCE_PRICES = {
    "server": {
        "price": 150_000.0,
        "unit": "เครื่อง",
        "spec_note": "Rack Server 2U, CPU 16 Cores, RAM 64GB, SSD 2TB",
        "source": "ราคากลาง กระทรวงดิจิทัลเพื่อเศรษฐกิจและสังคม (MDES) ปี 2569"
    },
    "laptop": {
        "price": 35_000.0,
        "unit": "เครื่อง",
        "spec_note": "Notebook CPU Intel Core i7, RAM 16GB, SSD 512GB",
        "source": "ราคากลาง สำนักงบประมาณ ปี 2569"
    },
    "desktop": {
        "price": 25_000.0,
        "unit": "เครื่อง",
        "spec_note": "Desktop CPU Intel Core i5, RAM 16GB, HDD 1TB",
        "source": "ราคากลาง สำนักงบประมาณ ปี 2569"
    },
    "switch": {
        "price": 45_000.0,
        "unit": "ตัว",
        "spec_note": "Network Switch 48 Port Gigabit Managed",
        "source": "ราคากลาง กระทรวงดิจิทัลเพื่อเศรษฐกิจและสังคม ปี 2569"
    },
    "firewall": {
        "price": 120_000.0,
        "unit": "ชุด",
        "spec_note": "Enterprise Firewall รองรับ 1Gbps throughput",
        "source": "ราคากลาง กระทรวงดิจิทัลเพื่อเศรษฐกิจและสังคม ปี 2569"
    },
    "ups": {
        "price": 18_000.0,
        "unit": "ชุด",
        "spec_note": "UPS 2000VA / 1800W พร้อมแบตเตอรี่",
        "source": "ราคากลาง สำนักงบประมาณ ปี 2569"
    },
}

# ─────────────────────────────────────────────
# Vendor Blacklist (Simulated)
# In production, this would query the NACC/PDMO blacklist database.
# ─────────────────────────────────────────────
_BLACKLISTED_VENDORS = [
    {
        "name_keywords": ["scam company", "bad vendor", "delay corp"],
        "tax_id": None,
        "reason": "ประวัติผิดสัญญาซ้ำซาก ล่าช้าส่งมอบงาน"
    },
    {
        "name_keywords": [],
        "tax_id": "1234567890123",
        "reason": "คดีทุจริตภาษีมูลค่าเพิ่ม"
    },
    {
        "name_keywords": [],
        "tax_id": "9999999999999",
        "reason": "ถูกศาลสั่งระงับการดำเนินกิจการ"
    },
]


@mcp.tool()
def query_reference_price(hardware_type: str, quantity: int = 1) -> dict:
    """
    ดึงราคากลางอ้างอิงสำหรับฮาร์ดแวร์/อุปกรณ์จากฐานข้อมูลราคากลาง
    ใช้เพื่อตรวจสอบว่างบประมาณในโครงการสอดคล้องกับราคามาตรฐานหรือไม่

    Args:
        hardware_type: ประเภทฮาร์ดแวร์ (เช่น server, laptop, switch, firewall, ups)
        quantity: จำนวนที่ต้องการ (default: 1)

    Returns:
        dict ที่ประกอบด้วย reference_price_thb, spec_note, source
    """
    hw_lower = hardware_type.lower().strip()

    # Find matching category
    matched_key = None
    for key in _REFERENCE_PRICES:
        if key in hw_lower or hw_lower in key:
            matched_key = key
            break

    if matched_key:
        item = _REFERENCE_PRICES[matched_key]
        unit_price = item["price"]
        total_price = unit_price * quantity
        return {
            "hardware_type": hardware_type,
            "quantity": quantity,
            "unit_price_thb": unit_price,
            "total_price_thb": total_price,
            "unit": item["unit"],
            "spec_note": item["spec_note"],
            "source": item["source"],
            "status": "found"
        }

    return {
        "hardware_type": hardware_type,
        "quantity": quantity,
        "unit_price_thb": None,
        "total_price_thb": None,
        "status": "not_found",
        "message": f"ไม่พบข้อมูลราคากลางสำหรับ '{hardware_type}' ในฐานข้อมูล กรุณาตรวจสอบด้วยตนเอง",
        "available_types": list(_REFERENCE_PRICES.keys())
    }


@mcp.tool()
def check_vendor_blacklist(vendor_name: str, tax_id: str = None) -> dict:
    """
    ตรวจสอบว่าบริษัทผู้รับเหมาหรือ Vendor อยู่ในรายการต้องห้ามหรือไม่
    จำลองการเชื่อมต่อกับฐานข้อมูลบัญชีดำของหน่วยงานกำกับดูแล

    Args:
        vendor_name: ชื่อบริษัทหรือ Vendor
        tax_id: เลขประจำตัวผู้เสียภาษี (13 หลัก, optional)

    Returns:
        dict ที่ประกอบด้วย is_blacklisted, reason, recommendation
    """
    vendor_lower = vendor_name.lower() if vendor_name else ""
    is_blacklisted = False
    reason = None
    matched_record = None

    for record in _BLACKLISTED_VENDORS:
        # Check by name keywords
        if any(kw in vendor_lower for kw in record["name_keywords"]):
            is_blacklisted = True
            matched_record = record
            break
        # Check by Tax ID
        if tax_id and record["tax_id"] and tax_id.strip() == record["tax_id"]:
            is_blacklisted = True
            matched_record = record
            break

    if is_blacklisted and matched_record:
        reason = matched_record["reason"]

    return {
        "vendor_name": vendor_name,
        "tax_id": tax_id,
        "is_blacklisted": is_blacklisted,
        "reason": reason,
        "recommendation": (
            "❌ ไม่ควรดำเนินการจัดซื้อจัดจ้างกับ Vendor รายนี้ กรุณาเลือก Vendor รายอื่น"
            if is_blacklisted
            else "✅ ไม่พบประวัติในรายการต้องห้าม สามารถดำเนินการต่อได้"
        ),
        "checked_at": __import__("datetime").datetime.now().isoformat()
    }


@mcp.tool()
def list_available_hardware_types() -> dict:
    """
    แสดงรายการประเภทฮาร์ดแวร์ทั้งหมดที่มีข้อมูลราคากลางในระบบ

    Returns:
        dict ที่ประกอบด้วย available_types และ summary ของราคา
    """
    summary = []
    for key, item in _REFERENCE_PRICES.items():
        summary.append({
            "type": key,
            "unit_price_thb": item["price"],
            "unit": item["unit"],
            "spec_note": item["spec_note"]
        })

    return {
        "total_types": len(summary),
        "hardware_list": summary,
        "source_note": "ราคาอ้างอิงปี 2569 — กรุณาตรวจสอบและอัปเดตตามประกาศล่าสุด"
    }

# ─────────────────────────────────────────────
# Knowledge MCP Feature (New)
# ─────────────────────────────────────────────

@mcp.tool()
def get_tor_standards(project_type: str = "general") -> str:
    """
    ดึงข้อมูลมาตรฐานการเขียน TOR สำหรับโครงการประเภทต่างๆ
    Args:
        project_type: ประเภทโครงการ (เช่น server, software, general)
    """
    standards = {
        "server": "1. ต้องระบุ SLA uptime ไม่ต่ำกว่า 99.9% 2. ต้องมีการรับประกันอย่างน้อย 3 ปี แบบ On-site 3. มีเจ้าหน้าที่ MA สนับสนุน 24x7",
        "software": "1. ต้องระบุว่า Source Code ตกเป็นของหน่วยงานผู้ว่าจ้าง 2. ต้องมีการทดสอบ Security UAT ก่อนส่งมอบ 3. ต้องมีการฝึกอบรมผู้ใช้งาน",
        "general": "1. แบ่งงวดงานให้สอดคล้องกับงบประมาณ 2. กำหนดผลส่งมอบให้ชัดเจนและตรวจสอบได้ 3. ระบุค่าปรับกรณีส่งมอบล่าช้า 0.1% - 0.2% ต่อวัน"
    }
    return standards.get(project_type.lower(), standards["general"])

@mcp.tool()
def get_procurement_regulations() -> str:
    """
    ดึงข้อมูลระเบียบการจัดซื้อจัดจ้างภาครัฐที่อัปเดตล่าสุด
    """
    return (
        "สรุประเบียบจัดซื้อจัดจ้างปี 2569:\n"
        "- งบประมาณไม่เกิน 500,000 บาท: สามารถใช้วิธีเฉพาะเจาะจงได้ โดยอ้างอิงราคากลางล่าสุด\n"
        "- งบประมาณเกิน 500,000 บาท: ต้องใช้วิธี e-bidding และต้องมีการทำประชาพิจารณ์ TOR\n"
        "- การจ่ายเงินล่วงหน้า: สามารถทำได้ไม่เกิน 15% ของมูลค่าสัญญา และต้องมีหนังสือค้ำประกัน\n"
    )

@mcp.tool()
def get_acceptance_checklist(project_type: str = "general") -> list:
    """
    ดึงรายการ Checklist สำหรับการตรวจรับพัสดุ
    """
    base_checklist = [
        "ตรวจสอบจำนวนรายการว่าครบถ้วนตามสัญญา",
        "ตรวจสอบเอกสารรายงานความคืบหน้า (Progress Report)",
        "ตรวจสอบใบส่งมอบงานและใบแจ้งหนี้"
    ]
    if project_type.lower() == "server":
        base_checklist.extend(["ตรวจสอบหมายเลข Serial Number เทียบกับสัญญา", "ตรวจสอบผลการทดสอบการทำงานของฮาร์ดแวร์ (Hardware Diagnostic)"])
    elif project_type.lower() == "software":
        base_checklist.extend(["ตรวจสอบผลการทดสอบ UAT จากผู้ใช้งาน", "ตรวจสอบ Source Code และเอกสาร System Manual"])
        
    return base_checklist

if __name__ == "__main__":
    print("Starting SmartTOR Knowledge MCP Server...")
    print("Available tools: query_reference_price, check_vendor_blacklist, list_available_hardware_types, get_tor_standards, get_procurement_regulations, get_acceptance_checklist")
    mcp.run()
