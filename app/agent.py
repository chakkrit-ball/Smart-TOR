import os
import sys
from dotenv import load_dotenv
from app.memory import retrieve_similar_projects, format_memory_context
from app.validator_agent import evaluate_tor

# Import MCP Tools
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from mcp_server import get_tor_standards, get_procurement_regulations, get_acceptance_checklist

load_dotenv()

SKILLS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.agents', 'skills')

def load_skill_prompt(skill_name: str) -> str:
    skill_path = os.path.join(SKILLS_DIR, skill_name, 'SKILL.md')
    if os.path.exists(skill_path):
        with open(skill_path, 'r', encoding='utf-8') as f:
            return f.read()
    return ""

def determine_skill(budget: float, has_server: bool) -> str:
    """Smart Routing Logic (Budget Agent)"""
    if has_server or budget > 1000000:
        return 'tor-skill-enterprise-server'
    elif budget > 500000:
        return 'tor-skill-1m'
    else:
        return 'tor-skill-500k'

def generate_tor(tor_data: dict) -> str:
    """
    Multi-Agent Orchestrator Pipeline:
    Requirement → Budget → Policy → Memory → TOR Writer → Validator
    """
    
    # 1. Budget Agent (Smart Routing)
    skill_name = determine_skill(tor_data['budget'], tor_data.get('has_server', False))
    system_prompt = load_skill_prompt(skill_name)
    
    # 2. Memory Agent (Retrieve context)
    similar_projects = retrieve_similar_projects(
        tor_data.get('project_name', ''), 
        tor_data.get('scope', '')
    )
    memory_context = format_memory_context(similar_projects)
    
    # 3. Policy Agent (Knowledge MCP)
    project_type = "server" if tor_data.get('has_server') else "general"
    standards = get_tor_standards(project_type)
    regulations = get_procurement_regulations()
    checklist = "\n".join(f"- {c}" for c in get_acceptance_checklist(project_type))
    
    mcp_context = f"""
    ข้อมูลจาก Knowledge MCP (Policy & Standards):
    [มาตรฐาน TOR]: {standards}
    [ระเบียบจัดซื้อ]: 
    {regulations}
    [Checklist การตรวจรับ]:
    {checklist}
    """
    
    # 4. Requirement Preparation
    user_prompt = f"""
    ข้อมูลโครงการ (Requirement Agent):
    - ชื่อโครงการ: {tor_data.get('project_name')}
    - วัตถุประสงค์: {tor_data.get('objectives')}
    - ขอบเขตงาน: {tor_data.get('scope')}
    - งบประมาณ: {tor_data.get('budget')} บาท
    - ผลส่งมอบ: {tor_data.get('deliverables')}
    - ระยะเวลา: {tor_data.get('timeline')}
    
    {memory_context}
    
    {mcp_context}
    """
    
    if tor_data.get('has_server'):
        sd = tor_data.get('server_details', {})
        user_prompt += f"\nรายละเอียด Server: CPU {sd.get('cpu')} cores, RAM {sd.get('ram')} GB, Storage {sd.get('storage')} TB, จำนวน {sd.get('qty')} เครื่อง\n"
        
    tor_content = ""
    api_key = os.environ.get("GEMINI_API_KEY")
    
    # 4. TOR Writer Agent
    if api_key:
        try:
            from google import genai
            from google.genai import types
            
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.2
                )
            )
            tor_content = response.text
        except Exception as e:
            print(f"Error generating TOR with AI: {e}")
            pass
            
    if not tor_content:
        # Fallback Mock (TOR Writer Agent)
        tor_content = f"### [ร่างเอกสาร TOR สร้างโดย {skill_name}]\n\n"
        tor_content += f"**โครงการ:** {tor_data.get('project_name')}\n"
        tor_content += f"**งบประมาณ:** {tor_data.get('budget'):,.2f} บาท\n\n"
        tor_content += "---\n(เนื้อหา TOR จะถูกสร้างตาม Instruction ของ Skill และ Agent Memory)\n"
        tor_content += "\n" + memory_context + "\n"
        tor_content += "\n" + mcp_context + "\n"
        tor_content += "\n> ⚠️ *หมายเหตุ: นี่คือข้อมูลจำลองเนื่องจากไม่ได้ตั้งค่า GEMINI_API_KEY ไว้ในระบบ*"

    # 5. Reflection / Validator Agent
    evaluation = evaluate_tor(tor_content, tor_data)
    
    # Render Evaluation Dashboard directly into the TOR content for display
    dashboard_html = f"""
<div style="background-color: #f8f9fa; padding: 20px; border-radius: 10px; margin-bottom: 20px; border: 1px solid #dee2e6;">
    <h3 style="margin-top: 0; color: #173F5F;">📊 AI Evaluation Dashboard (Validator Agent)</h3>
    <div style="display: flex; justify-content: space-between; margin-bottom: 15px;">
        <div style="text-align: center; flex: 1;">
            <div style="font-size: 24px; font-weight: bold; color: {'#28a745' if evaluation['quality_score'] >= 80 else '#ffc107'};">{evaluation['quality_score']}/100</div>
            <div style="font-size: 12px; color: #6c757d; text-transform: uppercase;">Quality Score</div>
        </div>
        <div style="text-align: center; flex: 1;">
            <div style="font-size: 24px; font-weight: bold; color: {'#28a745' if evaluation['completeness'] >= 80 else '#ffc107'};">{evaluation['completeness']}/100</div>
            <div style="font-size: 12px; color: #6c757d; text-transform: uppercase;">Completeness</div>
        </div>
        <div style="text-align: center; flex: 1;">
            <div style="font-size: 24px; font-weight: bold; color: {'#28a745' if evaluation['compliance'] >= 80 else '#dc3545'};">{evaluation['compliance']}/100</div>
            <div style="font-size: 12px; color: #6c757d; text-transform: uppercase;">Compliance</div>
        </div>
        <div style="text-align: center; flex: 1;">
            <div style="font-size: 24px; font-weight: bold; color: {'#28a745' if evaluation['risk_level'] == 'Low' else '#ffc107' if evaluation['risk_level'] == 'Medium' else '#dc3545'};">{evaluation['risk_level']}</div>
            <div style="font-size: 12px; color: #6c757d; text-transform: uppercase;">Risk Level</div>
        </div>
    </div>
    <div style="background: white; padding: 10px; border-radius: 5px; border-left: 4px solid #1A6A9A;">
        <strong>Feedback:</strong> {evaluation['feedback']}
    </div>
</div>
    """
    
    return dashboard_html + "\n\n" + tor_content

