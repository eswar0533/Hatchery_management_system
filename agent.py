#!/usr/bin/env python3
# DriveReady OPC 2026 - Agentic AI in Aquaculture
# Roll Number: 24P31A4281
# Central Hatchery Management Agent CLI
# Domain: Hanuman Sri Hatcharies / Coastal Andhra Pradesh

import os
import sys

# Import Day 6 Router workflow & Day 7 HITL Approval workflow
from day6.task6 import graph
from day7.app import run_single_order

def banner():
    print("=" * 78)
    print("🦐  HANUMAN SRI HATCHERIES - AI HATCHERY MANAGEMENT AGENT  🦐")
    print("    Roll Number: 24P31A4281 | Coastal Aquaculture (Andhra Pradesh)")
    print("=" * 78)
    print("Ask any question regarding:")
    print(" • Larval Rearing (Nauplii N1-N5, Zoea Z1-Z3, Mysis M1-M3, PL10-PL15)")
    print(" • Nutrition (Microalgae: Chaetoceros/Thalassiosira, Artemia, Artificial Micro-diets)")
    print(" • Water Quality Monitoring (DO, Ammonia, pH, Salinity, Temperature)")
    print(" • Disease Biosecurity & PCR Screening (WSSV, EHP, AHPND, Vibrio)")
    print(" • Production Math & Seed Booking for Andhra Pradesh Districts")
    print(" • Day 7 Owner Approval Mode: prefix with '/approve <order>' or ask to book seeds")
    print(" • English & Telugu (తెలుగు) supported natively")
    print("Type 'exit' or 'quit' to close the assistant.")
    print("-" * 78)

def main():
    banner()
    
    # If arguments are passed on CLI, execute directly
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        print(f"\n[QUERY]: {query}\n" + "-" * 78)
        for update in graph.stream({"message": query, "intent": "", "department": "", "reply": ""}):
            for node_name, node_state in update.items():
                if node_name != "classify" and node_state.get("reply"):
                    print(f"[REPLY - {node_name.upper()}]:\n{node_state.get('reply')}\n")
        return

    # Interactive loop
    while True:
        try:
            user_input = input("\n[Farmer / Technician]: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "bye", "q"]:
                print("\nThank you for consulting Hanuman Sri Hatcharies. Happy Farming!\n")
                break

            if user_input.lower().startswith("/approve"):
                order_msg = user_input[len("/approve"):].strip()
                if not order_msg:
                    print("Usage: /approve I'm Ravi from Konaseema, 2 lakhs Vannamei PL12 for 2026-12-24")
                    continue
                try:
                    res = run_single_order(order_msg)
                    print(f"\n[DAY 7 OPERATIONS/DECLINE]:\n{res['reply']}\n")
                except Exception as e:
                    print(f"\n[DAY 7 SALES VALIDATION REJECTED]: {e}\n")
                continue

            print("-" * 78)
            for update in graph.stream({"message": user_input, "intent": "", "department": "", "reply": ""}):
                for node_name, node_state in update.items():
                    if node_name == "classify":
                        print(f"  [ROUTED TO]: {node_state.get('department')} (Intent: {node_state.get('intent')})")
                    elif node_state.get("reply"):
                        print(f"\n[RESPONSE]:\n{node_state.get('reply')}\n")
            print("-" * 78)
        except (KeyboardInterrupt, EOFError):
            print("\nExiting. Thank you!")
            break

if __name__ == "__main__":
    main()
