import os

# Simulated vector database / memory storage of past projects
_PAST_TORS = [
    {
        "id": "TOR-2025-001",
        "project_name": "จัดซื้อเซิร์ฟเวอร์สำหรับระบบฐานข้อมูลหลัก",
        "scope_keywords": ["server", "database", "เซิร์ฟเวอร์", "ฐานข้อมูล"],
        "budget": 1200000,
        "key_lessons": "ควรระบุ SLA การเข้าแก้ไขปัญหาภายใน 4 ชั่วโมง"
    },
    {
        "id": "TOR-2025-042",
        "project_name": "พัฒนาระบบแดชบอร์ดรายงานผลผู้บริหาร",
        "scope_keywords": ["dashboard", "report", "แดชบอร์ด", "รายงาน", "web"],
        "budget": 450000,
        "key_lessons": "การตรวจรับควรแบ่งเป็น 2 งวดเพื่อลดความเสี่ยงการส่งมอบงานล่าช้า"
    },
    {
        "id": "TOR-2024-118",
        "project_name": "จัดซื้ออุปกรณ์เครือข่ายทดแทนของเดิม",
        "scope_keywords": ["network", "switch", "เครือข่าย", "อุปกรณ์"],
        "budget": 850000,
        "key_lessons": "ต้องระบุการรับประกันอย่างน้อย 3 ปีพร้อม On-site service"
    }
]

def retrieve_similar_projects(project_name: str, scope: str = "") -> list:
    """
    Agent Memory Feature
    Retrieves past TORs or projects that are similar to the current request.
    This simulates a RAG (Retrieval-Augmented Generation) pipeline using a Vector DB.
    """
    similar_projects = []
    query_text = (project_name + " " + scope).lower()
    
    for past_tor in _PAST_TORS:
        # Simple keyword matching simulation
        match_count = sum(1 for kw in past_tor["scope_keywords"] if kw.lower() in query_text)
        
        # If there's a match, add it to the results
        if match_count > 0:
            similar_projects.append({
                "project_id": past_tor["id"],
                "project_name": past_tor["project_name"],
                "relevance_score": match_count,
                "key_lessons": past_tor["key_lessons"]
            })
            
    # Sort by relevance score
    similar_projects.sort(key=lambda x: x["relevance_score"], reverse=True)
    
    return similar_projects

def format_memory_context(similar_projects: list) -> str:
    """Formats the memory results into a context string for the LLM."""
    if not similar_projects:
        return "ไม่มีข้อมูลโครงการในอดีตที่ใกล้เคียง"
        
    context = "ข้อมูลอ้างอิงจากโครงการในอดีตที่คล้ายคลึงกัน (Lessons Learned):\n"
    for p in similar_projects:
        context += f"- โครงการ '{p['project_name']}' ({p['project_id']}): บทเรียนสำคัญคือ {p['key_lessons']}\n"
        
    return context
