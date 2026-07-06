from app.security import mask_sensitive_budget, is_vendor_blacklisted

def test_mask_sensitive_budget():
    text = "มีงบประมาณ 1,500,000 บาท สำหรับโครงการนี้"
    masked = mask_sensitive_budget(text)
    assert "[CONFIDENTIAL BUDGET]" in masked
    assert "1,500,000" not in masked

def test_mask_sensitive_budget_thb():
    text = "Cost is 50000 THB"
    masked = mask_sensitive_budget(text)
    assert "[CONFIDENTIAL BUDGET]" in masked
    assert "50000" not in masked

def test_is_vendor_blacklisted():
    assert is_vendor_blacklisted("Bad Vendor Co., Ltd.") == True
    assert is_vendor_blacklisted("Good Company") == False
