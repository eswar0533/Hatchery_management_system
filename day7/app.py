# DriveReady OPC 2026 - Agentic AI in Aquaculture
# Roll Number: 24P31A4281
# Day 7 - File 3: app.py (Terminal Runner with thread_id, __interrupt__ & Command(resume=...))
# Domain: Hanuman Sri Hatcharies / Coastal Aquaculture (AP)

import os
import sys
import uuid

# Ensure repository root is importable when executed as `python day7/app.py`
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from day7.graph import Command, graph


def run_single_order(message: str, owner_decision: str = None) -> dict:
    """
    Runs one order through the 4-node Day 7 approval graph:
      START -> sales -> owner_approval (interrupt) -> [operations | decline] -> END
    If owner_decision is None, prompts interactively in the terminal.
    """
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke({"message": message}, config)
    if "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        order = payload["order"]
        print(
            f"\n[OWNER APPROVAL REQUIRED | thread={thread_id[:8]}]\n"
            f"  {order['summary_line']}\n"
            f"  Species: {order['species']} ({order['pl_stage']}) | Subtotal: Rs {order['subtotal_inr']:,.0f} "
            f"| Discount: {order['discount_percent']}% | Final: Rs {order['total_inr']:,.0f}"
        )
        if owner_decision is None:
            answer = input("  Approve this order? (yes / no): ").strip()
        else:
            answer = owner_decision
            print(f"  [Simulated Owner Decision]: {answer}")
        result = graph.invoke(Command(resume=answer), config)

    return result


def run_demo_scenarios():
    """Demonstrates all 3 Day 7 test cases: Approved, Declined, and Pydantic Validation Rejection."""
    print("=" * 75)
    print("HANUMAN SRI HATCHERIES - DAY 7 APPROVAL GRAPH DEMO")
    print("=" * 75)

    scenarios = [
        (
            "SCENARIO 1: Valid order -> Owner approves (yes)",
            "I'm Ravi from Konaseema, phone 9848011223, I need 2 lakhs of Vannamei PL12 for 2026-12-24",
            "yes",
        ),
        (
            "SCENARIO 2: Valid order with 10% discount -> Owner declines (no)",
            "This is Srinivas from Bapatla, phone 9440123456, book 5 lakhs Black Tiger PL15 for 2026-12-28 with 10% discount",
            "no",
        ),
        (
            "SCENARIO 3: Invalid product -> Stopped at Sales validation (owner never interrupted)",
            "I want 3 donuts for Friday",
            None,
        ),
    ]

    for title, msg, decision in scenarios:
        print(f"\n--- {title} ---")
        print(f"Customer: {msg}")
        try:
            res = run_single_order(msg, owner_decision=decision)
            print("Bot:", res["reply"])
        except Exception as e:
            print("Bot: Sorry, I couldn't process that booking. Please send name, species (Vannamei/Monodon), quantity in lakhs, and date.")
            print(f"   (Validation stopped before owner_approval: {e})")


def interactive_loop():
    print("=" * 75)
    print("HANUMAN SRI HATCHERIES - DAY 7 INTERACTIVE OWNER APPROVAL CLI")
    print("Type a seed booking message, 'demo' to run 3 scenarios, or 'quit' to exit.")
    print("Example: I'm Ravi from Konaseema, 2 lakhs Vannamei PL12 for 2026-12-24")
    print("=" * 75)

    while True:
        try:
            msg = input("\nCustomer (or 'demo' / 'quit'): ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting Day 7 CLI.")
            break

        if not msg:
            continue
        if msg.lower() in ("quit", "exit", "q"):
            break
        if msg.lower() == "demo":
            run_demo_scenarios()
            continue

        try:
            res = run_single_order(msg)
            print("Bot:", res["reply"])
        except Exception as e:
            print("Bot: Sorry, I couldn't read that booking. Please send farmer name, species, quantity in lakhs, and date.")
            print("   (error:", e, ")")


if __name__ == "__main__":
    if "--demo" in sys.argv or not sys.stdin.isatty():
        run_demo_scenarios()
    else:
        interactive_loop()
