def generate_gantt_milestones(budget: float, has_server: bool) -> list:
    """Generates project milestones dynamically based on budget and requirements."""
    milestones = []
    milestones.append({"step": "1. Requirements Gathering & Sign-off", "duration": "1 week"})
    
    if budget > 500000:
        milestones.append({"step": "2. Detailed System Architecture Design", "duration": "2 weeks"})
    else:
        milestones.append({"step": "2. Basic System Design", "duration": "1 week"})
    
    if has_server:
        milestones.append({"step": "3. Hardware Procurement & Shipping", "duration": "4 weeks"})
        milestones.append({"step": "4. Data Center Installation & Configuration", "duration": "2 weeks"})
        
    milestones.append({"step": "5. Development & Implementation Phase", "duration": "4-6 weeks"})
    
    if budget > 1000000 or has_server:
        milestones.append({"step": "6. Performance, Security, and Stress Testing", "duration": "3 weeks"})
    else:
        milestones.append({"step": "6. User Acceptance Testing (UAT)", "duration": "2 weeks"})
        
    milestones.append({"step": "7. Final Deployment & Go-Live", "duration": "1 week"})
    
    return milestones
