#!/usr/bin/env python3
"""Restore 1005 role to sales after demo (demo helper)."""
import sqlite3
con = sqlite3.connect('mock-crm/crm.db')
con.execute("UPDATE staff SET role='sales' WHERE staff_no='1005'")
con.commit()
print("lab restored")
