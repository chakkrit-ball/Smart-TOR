from app.agent import determine_skill

def test_determine_skill_500k():
    assert determine_skill(400000, False) == 'tor-skill-500k'

def test_determine_skill_1m():
    assert determine_skill(800000, False) == 'tor-skill-1m'

def test_determine_skill_enterprise_budget():
    assert determine_skill(1200000, False) == 'tor-skill-enterprise-server'

def test_determine_skill_enterprise_server():
    assert determine_skill(300000, True) == 'tor-skill-enterprise-server'
