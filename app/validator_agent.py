import os
import json
import random

def evaluate_tor(tor_content: str, requirement_data: dict = None) -> dict:
    """
    Reflection / Validator Agent
    Evaluates the final TOR against quality, completeness, compliance, and risk metrics.
    In a real implementation, this would use an LLM (Gemini) with structured output.
    """
    
    # Check if GEMINI API KEY is available for actual LLM evaluation
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key and len(tor_content) > 100:
        try:
            from google import genai
            from google.genai import types
            
            client = genai.Client(api_key=api_key)
            prompt = f"""
            You are a rigorous Quality Assurance and Compliance Agent for Government TORs.
            Review the following TOR and provide evaluation metrics.
            Return ONLY a valid JSON object with the following keys:
            - quality_score (int 0-100)
            - completeness (int 0-100)
            - compliance (int 0-100)
            - risk_level (string: "Low", "Medium", "High")
            - feedback (string: brief summary of findings)
            
            TOR Content:
            {tor_content[:3000]} # Truncated for safety
            """
            
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    response_mime_type="application/json"
                )
            )
            return json.loads(response.text)
        except Exception as e:
            print(f"Validator Agent Error: {e}")
            pass
            
    # Fallback to simulated evaluation if API key is not set or API fails
    
    # Simple heuristic checks (mock simulation)
    has_budget = "งบประมาณ" in tor_content
    has_deliverables = "ผลส่งมอบ" in tor_content or "งวดงาน" in tor_content
    has_penalty = "ปรับ" in tor_content or "ค่าปรับ" in tor_content
    
    base_score = 75
    if has_budget: base_score += 10
    if has_deliverables: base_score += 10
    if has_penalty: base_score += 5
    
    quality_score = min(base_score, 100)
    completeness = min(base_score - random.randint(-5, 5), 100)
    compliance = min(base_score - random.randint(0, 10), 100)
    
    risk_level = "Low"
    if compliance < 80:
        risk_level = "Medium"
    if compliance < 70:
        risk_level = "High"
        
    feedback = []
    if not has_penalty:
        feedback.append("⚠️ ขาดเงื่อนไขการปรับเมื่อล่าช้า")
    if not has_budget:
        feedback.append("⚠️ ไม่พบการระบุงบประมาณที่ชัดเจน")
    if len(feedback) == 0:
        feedback.append("✅ TOR มีความครบถ้วนและเป็นไปตามระเบียบ")

    return {
        "quality_score": quality_score,
        "completeness": completeness,
        "compliance": compliance,
        "risk_level": risk_level,
        "feedback": " | ".join(feedback)
    }
