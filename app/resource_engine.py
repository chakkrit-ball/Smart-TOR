import json
import os

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database')
TEAM_POOL_FILE = os.path.join(DB_DIR, 'team_pool.json')

def load_team_pool():
    if os.path.exists(TEAM_POOL_FILE):
        with open(TEAM_POOL_FILE, 'r', encoding='utf-8') as f:
            return json.load(f).get('max_resources', {})
    return {}

def calculate_required_resources(budget: float, has_server: bool) -> dict:
    """Calculates the number of required staff based on budget"""
    req = {
        "Project Manager": 1,
        "Business Analyst": 1,
        "Developer": 1,
        "QA/Tester": 1,
        "System / Infra Engineer": 0
    }
    
    # Scale developers and BAs based on budget
    if budget > 500000:
        req["Developer"] += 1
    if budget > 1000000:
        req["Developer"] += 1
        req["Business Analyst"] += 1
        req["QA/Tester"] += 1
        
    if has_server:
        req["System / Infra Engineer"] = 1
        # Increase developer need slightly if there's complex hardware
        req["Developer"] += 1
        
    return req

def validate_resources(required: dict, pool: dict) -> list:
    """Returns a list of warnings if required > pool"""
    warnings = []
    for role, count in required.items():
        available = pool.get(role, 0)
        if count > available:
            warnings.append(f"⚠️ คำเตือน: ตำแหน่ง {role} มีกำลังพลจำกัด (มี {available} คน แต่ต้องการใช้ {count} คน)")
    return warnings

def analyze_resources(tor_data: dict) -> dict:
    req = calculate_required_resources(tor_data['budget'], tor_data['has_server'])
    pool = load_team_pool()
    warnings = validate_resources(req, pool)
    
    return {
        "required_team": req,
        "warnings": warnings,
        "is_safe": len(warnings) == 0
    }
