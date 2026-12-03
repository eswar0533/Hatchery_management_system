# Project Abstract

## Title
**Agentic AI Shrimp Hatchery Management System with Human-in-the-Loop Owner Approval**

**Enterprise Case Study:** Hanuman Sri Hatcharies (Coastal Andhra Pradesh, India)  
**Module:** DriveReady OPC 2026 — Agentic AI in Aquaculture  
**Roll Number:** 24P31A4281  

---

## Abstract

Commercial shrimp hatcheries along coastal Andhra Pradesh face high operational complexity across biological stage management (*Litopenaeus vannamei* and *Penaeus monodon* from Nauplii N1–N5 and Zoea Z1–Z3 to Mysis M1–M3 and Post-Larvae PL10–PL15), strict water-quality monitoring (temperature, salinity, pH, dissolved oxygen, and total ammonia), pathogen biosecurity screening (WSSV, EHP, AHPND under Coastal Aquaculture Authority and MPEDA norms), and high-value farmer seed bookings. Single-prompt chatbots often fail in such environments because mixing customer conversation, laboratory diagnostics, and irreversible booking writes inside one agent leads to tool confusion, inconsistent rules, and unapproved records.

This project designs and implements a **7-module Level 3 Multi-Agent Hatchery Management System** built with Python, LangChain, LangGraph, Pydantic, ChromaDB, and SQLite. Starting from foundational LLM integration (Day 1) and bilingual **English and Telugu (`తెలుగు`)** conversational tools with sliding memory and call tracing (Day 2), the system progresses through LangChain LCEL pipelines and automated evaluation (Day 3), Pydantic-validated booking extraction and persistence (Day 4), ChromaDB Retrieval-Augmented Generation over 16 official hatchery Standard Operating Procedures with multi-tenant session isolation (Day 5), and a deterministic LangGraph Multi-Agent Router (Day 6) dividing work across specialized **Operations**, **Water Quality & Lab**, **Sales & Logistics**, and **Live Internet Search** handlers.

In **Day 7**, the booking pipeline is hardened into a real VS Code project layout (`.venv`, `.env`, `.gitignore`, `tools.py`, `graph.py`, `app.py`) with a **4-node Human-in-the-Loop (HITL) Approval Graph** (`START -> sales -> owner_approval -> operations / decline -> END`). The **Sales & Support** node validates incoming requests into a typed `SeedOrder` hand-off baton and computes INR pricing and discounts, while rejecting invalid orders before reaching the owner. Execution then pauses at `owner_approval` via LangGraph `interrupt()` and persistent checkpointing (`thread_id`), ensuring that **no order or discount is ever persisted until the hatchery owner explicitly approves** (`Command(resume="yes")`), routing declines to a polite non-writing branch.

Finally, all seven modules are unified into a working **Enterprise Localhost Web Platform (`app.py`)** and **CLI (`agent.py`)** backed by relational **SQLite (`hatchery.db`)** with Role-Based Access Control (Admin vs. Farmer), a real-time **Owner Approval Queue**, interactive Water Quality and Batch Production Yield tools, searchable SOPs, an Admin SQLite Query Studio, and a 9-case automated regression test suite. Every module supports graceful offline standalone execution alongside live Groq inference.

---

**Keywords:** Agentic AI, Multi-Agent Systems, LangGraph, Human-in-the-Loop (HITL), `interrupt()`, Checkpointing, Pydantic Structured Output, Retrieval-Augmented Generation (RAG), Shrimp Hatchery Management, Bilingual Aquaculture AI.
