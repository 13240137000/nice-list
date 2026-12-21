#!/usr/bin/env python3
"""Flip 1005 role in mock CRM (demo helper)."""
import sqlite3
con = sqlite3.connect('mock-crm/crm.db')
con.execute("UPDATE staff SET role='manager' WHERE staff_no='1005'")
con.commit()
print("CRM: 1005 sales -> manager (same valid ticket)")
