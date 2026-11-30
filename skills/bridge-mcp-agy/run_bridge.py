#!/usr/bin/env python3
"""
Quick launcher for Antigravity Omni-Bridge MCP (Gemini Web 1:1 AGY Access).
Delegates to universal bridge_manager.py with target 'agy'.
"""

import os
import subprocess
import sys

BRIDGE_MANAGER = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "bridge-mcp",
    "scripts",
    "bridge_manager.py",
)

if __name__ == "__main__":
    args = [sys.executable, BRIDGE_MANAGER, "start", "agy"] + sys.argv[1:]
    sys.exit(subprocess.call(args))
