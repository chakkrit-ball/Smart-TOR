from app.resource_engine import calculate_required_resources, validate_resources

def test_calculate_required_resources_basic():
    req = calculate_required_resources(400000, False)
    assert req["Developer"] == 1
    assert req["System / Infra Engineer"] == 0
    
def test_calculate_required_resources_server():
    req_server = calculate_required_resources(400000, True)
    assert req_server["System / Infra Engineer"] == 1
    assert req_server["Developer"] >= 1

def test_validate_resources_warning():
    required = {"Developer": 10}
    pool = {"Developer": 5}
    warnings = validate_resources(required, pool)
    assert len(warnings) == 1
    assert "Developer" in warnings[0]

def test_validate_resources_safe():
    required = {"Developer": 2}
    pool = {"Developer": 5}
    warnings = validate_resources(required, pool)
    assert len(warnings) == 0
