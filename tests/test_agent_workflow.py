"""
test_agent_workflow.py
Integration tests for the agent workflow and Google Sheets export.
"""
import pytest
from unittest.mock import patch, MagicMock
from app.agent import determine_skill, generate_tor
from app.project_plan import generate_gantt_milestones
from app.sheets_integration import generate_csv_export, is_configured


# ─────────────────────────────────────────────
# Agent Workflow Tests
# ─────────────────────────────────────────────

class TestAgentWorkflow:

    def test_fast_track_tor_has_content(self):
        """Fast-track TOR (budget <= 500k) should produce non-empty content."""
        tor_data = {
            "project_name": "ระบบทดสอบ Fast Track",
            "background": "ทดสอบหลักการและเหตุผล",
            "objectives": "ทดสอบวัตถุประสงค์",
            "scope": "ทดสอบขอบเขต",
            "budget": 400000.0,
            "deliverables": "ผลส่งมอบทดสอบ",
            "expected_outcomes": "ผลที่คาดว่าจะได้รับ",
            "timeline": "3 เดือน",
            "has_server": False,
            "server_details": {},
            "status": "กำลังดำเนินการสร้าง (Auto-generating)"
        }
        result = generate_tor(tor_data)
        assert result is not None
        assert len(result) > 0
        assert isinstance(result, str)

    def test_enterprise_tor_skill_routing(self):
        """Enterprise TOR (budget > 1M) must route to enterprise-server skill."""
        skill = determine_skill(1_500_000, False)
        assert skill == "tor-skill-enterprise-server"

    def test_server_tor_skill_routing(self):
        """Any project with server procurement must route to enterprise-server skill."""
        skill = determine_skill(200_000, True)
        assert skill == "tor-skill-enterprise-server"

    def test_tor_content_contains_project_name(self):
        """Generated TOR content should reference the project name."""
        tor_data = {
            "project_name": "โปรเจกต์ทดสอบอัตโนมัติ XYZ",
            "background": "",
            "objectives": "ทดสอบ",
            "scope": "ทดสอบ",
            "budget": 300000.0,
            "deliverables": "ทดสอบ",
            "expected_outcomes": "ทดสอบ",
            "timeline": "1 เดือน",
            "has_server": False,
            "server_details": {},
            "status": "กำลังดำเนินการสร้าง (Auto-generating)"
        }
        result = generate_tor(tor_data)
        assert "โปรเจกต์ทดสอบอัตโนมัติ XYZ" in result


# ─────────────────────────────────────────────
# Project Plan Tests
# ─────────────────────────────────────────────

class TestProjectPlan:

    def test_milestones_not_empty(self):
        """Milestone list should always have at least 3 steps."""
        milestones = generate_gantt_milestones(400_000, False)
        assert len(milestones) >= 3

    def test_server_milestones_include_procurement(self):
        """Server projects must include Hardware Procurement step."""
        milestones = generate_gantt_milestones(2_000_000, True)
        steps_text = " ".join(m["step"] for m in milestones)
        assert "Procurement" in steps_text or "Hardware" in steps_text

    def test_small_budget_milestones_no_procurement(self):
        """Non-server small projects should NOT have Procurement step."""
        milestones = generate_gantt_milestones(300_000, False)
        steps_text = " ".join(m["step"] for m in milestones)
        assert "Procurement" not in steps_text

    def test_every_milestone_has_step_and_duration(self):
        """Each milestone must have 'step' and 'duration' keys."""
        for budget in [200_000, 800_000, 2_000_000]:
            milestones = generate_gantt_milestones(budget, False)
            for m in milestones:
                assert "step" in m, f"Missing 'step' key: {m}"
                assert "duration" in m, f"Missing 'duration' key: {m}"


# ─────────────────────────────────────────────
# Google Sheets Integration Tests
# ─────────────────────────────────────────────

class TestSheetsIntegration:

    def test_csv_export_contains_project_name(self):
        """CSV export should contain the project name."""
        tor_data = {
            "project_name": "ทดสอบ CSV Export",
            "budget": 500_000,
            "has_server": False,
            "status": "เสร็จสิ้น (Completed)",
            "background": "",
            "objectives": "",
            "scope": "",
            "deliverables": "",
            "expected_outcomes": "",
            "timeline": "2 เดือน",
        }
        milestones = [{"step": "Step 1", "duration": "1 week"}]
        csv = generate_csv_export(tor_data, milestones)
        assert "ทดสอบ CSV Export" in csv

    def test_csv_export_contains_milestones(self):
        """CSV export should list milestone steps."""
        tor_data = {
            "project_name": "Test",
            "budget": 300_000,
            "has_server": False,
            "status": "เสร็จสิ้น",
            "background": "", "objectives": "", "scope": "",
            "deliverables": "", "expected_outcomes": "", "timeline": "",
        }
        milestones = [
            {"step": "Requirements Gathering", "duration": "1 week"},
            {"step": "Development", "duration": "4 weeks"},
        ]
        csv = generate_csv_export(tor_data, milestones)
        assert "Requirements Gathering" in csv
        assert "Development" in csv

    def test_is_configured_returns_bool(self):
        """is_configured() must always return a bool, never raise."""
        result = is_configured()
        assert isinstance(result, bool)
