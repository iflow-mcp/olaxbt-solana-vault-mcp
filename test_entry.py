#!/usr/bin/env python3
"""Test if the entry point works"""
import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(__file__))

# Try to import the module
try:
    import mcp_stdio
    print("✅ Successfully imported mcp_stdio module")
    print(f"Module has main function: {hasattr(mcp_stdio, 'main')}")
except Exception as e:
    print(f"❌ Failed to import mcp_stdio: {e}")
    sys.exit(1)