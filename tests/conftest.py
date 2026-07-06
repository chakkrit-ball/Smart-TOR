"""
conftest.py — Pytest configuration for Smart TOR Generator tests.
Adds the project root to sys.path so `app.*` imports work correctly.
"""
import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
