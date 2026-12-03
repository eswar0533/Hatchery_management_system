# DriveReady OPC 2026 - Agentic AI in Aquaculture
# Roll Number: 24P31A4281
# Day 7 - Task 7: VS Code Project Structure, Hand-offs & Owner Approval (HITL)
# Alias entry point matching day1/task1.py .. day6/task6.py conventions.

import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from day7.app import interactive_loop, run_demo_scenarios

if __name__ == "__main__":
    if "--interactive" in sys.argv and sys.stdin.isatty():
        interactive_loop()
    else:
        run_demo_scenarios()
