# Shrimp Hatchery Management System 🦐
### Agentic AI Architecture for Commercial Shrimp & Prawn Hatcheries
**Roll Number:** 24P31A4281  
**Module:** DriveReady OPC 2026 - Agentic AI in Aquaculture  
**Focus Enterprise:** Hanuman Sri Hatcharies | Coastal Andhra Pradesh, India  

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![LangChain](https://img.shields.io/badge/LangChain-LCEL-green.svg)](https://python.langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-orange.svg)](https://langchain-ai.github.io/langgraph/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG-purple.svg)](https://www.trychroma.com/)
[![Compliance](https://img.shields.io/badge/CAA%20%26%20MPEDA-Compliant-brightgreen.svg)](http://www.caa.gov.in/)

---

## Abstract

> Full standalone abstract available in [ABSTRACT.md](./ABSTRACT.md).

Commercial shrimp hatcheries require strict coordination across larval nutrition, water chemistry, PCR biosecurity (WSSV, EHP, AHPND), and farmer seed bookings. This project implements a **7-module Level 3 Multi-Agent Hatchery Management System** for **Hanuman Sri Hatcharies** (Coastal Andhra Pradesh) using Python, LangChain, LangGraph, Pydantic, ChromaDB, and SQLite. It combines bilingual **English & Telugu (`తెలుగు`)** technical advisory, RAG over 16 hatchery SOPs, live water and yield diagnostics, a deterministic Multi-Agent Router, and a **Day 7 Human-in-the-Loop (HITL) Owner Approval Graph** (`interrupt()` + `Command(resume=...)` + persistent checkpoints) so no seed booking or discount is saved without explicit owner approval—unified into a usable RBAC web platform (`app.py`) and CLI (`agent.py`).

---

## Overview

A shrimp hatchery is a specialized aquaculture facility where shrimp are bred, eggs are hatched, larvae are reared, and healthy, disease-free shrimp seeds (post-larvae) are produced for commercial shrimp farmers.

This repository implements a production-grade, 7-module **Agentic AI Hatchery Management System** modeled after the hands-on engineering pattern of the `DriveReady OPC 2026` framework. It automates technical laboratory monitoring, water quality parameter enforcement, larval feeding transitions (algae, Artemia, artificial diets), batch yield calculations, biosecurity compliance (WSSV, EHP, AHPND), customer bookings, multi-department workflow routing, and **Human-in-the-Loop (HITL) Owner Approval checkpoints** (`interrupt()` & `Command(resume=...)`).

---

## Repository Structure

```
Hatchery_management_system/
├── agent.py                     # Unified Interactive Multi-Agent Hatchery CLI (English & Telugu)
├── day1/
│   ├── task1.py                 # AI Hatchery Technical Assistant (OpenAI/Groq client, 10 Core Guidelines)
│   └── README.md                # Day 1 overview, operational guidelines & token tracking
├── day2/
│   ├── task2.py                 # Multi-Turn Assistant: Species Catalog, Water Checks & Bilingual (English & Telugu)
│   └── readme.md                # Day 2 sliding context window, @log_call tracing & water parameter guardrails
├── day3/
│   ├── task3.py                 # LangChain LCEL Hatchery Agent, Memory & Automated Evaluation Regression Suite
│   ├── readme.md                # Day 3 Agent vs Chatbot, LCEL chains, test metrics & regression analysis
│   └── tests.csv                # Automated regression test dataset for biological & regulatory queries
├── day4/
│   ├── task4.py                 # Tools, Pydantic Structured Output & Record Persistence (Google Sheets & JSON DB)
│   ├── readme.md                # Day 4 @tool function calling, Pydantic schemas, lead & batch tracking
│   └── hatchery_records.json   # Local database for seed orders & water assessments
├── day5/
│   ├── task5.py                 # RAG with ChromaDB Knowledge Base (16 Hatchery SOPs) & LangGraph Multi-Tenant Memory
│   └── readme.md                # Day 5 vector semantic search, biosecurity/disease protocols & session routing
├── day6/
│   ├── task6.py                 # Multi-Agent Router Workflow with LangGraph, Specialist Agents & Streaming Execution
│   └── readme.md                # Day 6 multi-agent state machine, Mermaid diagram & department division of labor
├── day7/
│   ├── tools.py                 # Day 7 VS Code dotenv setup, seed pricing & Operations CSV/SQLite persistence
│   ├── graph.py                 # Day 7 4-node Approval Graph (sales -> owner_approval interrupt -> operations/decline)
│   ├── app.py                   # Day 7 interactive CLI with thread_id checkpoints & Command(resume=...)
│   ├── task7.py                 # Day 7 automated 3-scenario demo & entry point
│   └── readme.md                # Day 7 architecture, VS Code setup, checkpoints & HITL documentation
├── app.py                       # Unified Enterprise Web Prototype (All Day 1–7 Features, RBAC, HITL Queue, SQLite)
├── database.py                  # Persistent SQLite database & Day 7 approval checkpoint store
├── chatbot_engine.py            # Bilingual English & Telugu AI Advisor with Day 7 Draft Extraction & Web Search
├── .env.example                 # Environment variable templates
├── .gitignore                   # Standard Python Git ignore rules
├── requirements.txt             # Project dependencies
└── README.md                    # Master documentation & technical guide
```

---

## Daily Modules Overview

### [Day 1 - Task 1: AI Hatchery Technical Assistant](./day1)
- Connects to high-throughput Groq inference (`openai/gpt-oss-20b`) via the OpenAI SDK with standalone fallback.
- Implements a 10-point domain guideline tailored for commercial shrimp hatcheries.
- Provides stage-specific biological advice and tracks token consumption metrics (`response.usage`).

### [Day 2 - Task 2: Multi-Turn Assistant with Catalog & Tools](./day2)
- Structured domain specifications for *Litopenaeus vannamei* (Whiteleg) and *Penaeus monodon* (Black Tiger).
- Four-part prompt architecture (`ROLE`, `FACTS`, `RULES`, `FORMAT`).
- Native **bilingual capability** (English and Telugu - తెలుగు) for coastal Andhra Pradesh aqua farmers and technicians.
- Tool instrumentation with `@log_call` decorator for runtime tracing.
- Sliding context window (`MAX_TURNS = 8`) and resilient exception handling (`RateLimitError`, `APIConnectionError`).

### [Day 3 - Task 3: LangChain LCEL Agent & Automated Regression Suite](./day3)
- Foundations of Agentic AI: Chatbot vs. Agent across the 4 pillars (Brain, Instructions, Tools, Memory).
- LCEL pipeline composition (`prompt | llm | StrOutputParser()`).
- Conversational state tracking with `MessagesPlaceholder("history")`.
- Automated quantitative regression suite (`tests.csv`) evaluating factual pass rates across water parameters, stages, biosecurity, and Indian regulations (100% accuracy).

### [Day 4 - Task 4: Tools, Structured Output & Record Persistence](./day4)
- LangChain `@tool` decorators: `get_species_profile`, `calculate_batch_production`, `evaluate_water_parameters`, and `record_seed_booking`.
- Type-safe schema validation with **Pydantic** (`SeedEnquiry` with `Literal` fields for AP coastal districts).
- Dual persistence: real-time cloud append to **Google Sheets** (`gspread`) and local fallback persistence (`hatchery_records.json`).
- 14-rule operational prompt enforcing customer confirmation and mandatory PCR screening disclaimers.

### [Day 5 - Task 5: RAG with ChromaDB & Multi-Tenant Memory](./day5)
- Embedded **ChromaDB** vector database indexing 16 official Hatchery Standard Operating Procedures (SOPs).
- Custom `@tool` `search_hatchery_sops` providing grounded semantic search across water treatment, feeding regimes, stress tests, and disease protocols.
- Multi-tenant state isolation using **LangGraph** `InMemorySaver` and `thread_id` session routing (`technician_tank_A1`, `lab_officer_02`).
- Safety fallback boundary enforcing polite refusal for questions outside aquaculture (100% test pass rate).

### [Day 6 - Task 6: Multi-Agent Router Workflow with LangGraph](./day6)
- Transitions from a single agent to a **Level 3 Multi-Agent Architecture**.
- Central deterministic router built with **LangGraph** (`StateGraph`, `START`, `END`, conditional routing).
- Shared `HatcheryState` schema passing state across specialized departments.
- Separation of concerns across 3 specialist agents:
  1. `operations_agent`: Larval stages (N1-N5, Z1-Z3, M1-M3, PL1-PL15), feeding cell counts, and yield math.
  2. `water_and_lab_agent`: Water parameter diagnostics (DO, ammonia, pH), biosecurity, and PCR screening (WSSV, EHP, AHPND).
  3. `sales_agent`: Seed pricing, logistics for AP districts, packing density, and booking registration.
- Step-by-step streaming execution (`graph.stream`) and Mermaid visual diagrams.

### [Day 7 - Task 7: VS Code Project, Hand-offs & Owner Approval (HITL)](./day7)
- Transitions from notebook experiments to a clean VS Code project layout (`.venv`, `.env`, `.gitignore`, `tools.py`, `graph.py`, `app.py`).
- Splits responsibilities into **Sales & Support** (extracts & validates `SeedOrder` via Pydantic, computes INR total & discount) and **Operations** (saves approved orders to `orders.csv` & SQLite).
- Implements a **4-node Approval Graph** (`START -> sales -> owner_approval -> [operations | decline] -> END`) compiled with a **checkpointer** and `thread_id`.
- Enforces **Human-in-the-Loop (HITL)** via `interrupt()` and `Command(resume=...)`: no seed booking or discount is ever saved until the hatchery owner approves (`yes`).

### Unified Working Prototype (`app.py`)
- Integrates all Day 1–7 modules into a single localhost web application (`python app.py`) backed by SQLite (`hatchery.db`) with Admin/Farmer Role-Based Access Control (RBAC), Bilingual English/Telugu Advisor, **Day 7 Owner Approval Queue**, Seed Bookings Manager, Water Quality Guard, Batch Yield Calculator, 16-SOP Library, SQLite Studio, and a 9-case Automated Regression Suite.

---

## Technical Aquaculture Knowledge Base

### 1. Shrimp Larval Developmental Stages
```
Fertilized Eggs (12-15 hrs)
         │
         ▼
Nauplius Stage (N1 – N5) ──► Yolk absorption (non-feeding, 36-48 hrs)
         │
         ▼
Zoea Stage (Z1 – Z3)     ──► Feeds on Microalgae (Chaetoceros, Thalassiosira) (4-5 days)
         │
         ▼
Mysis Stage (M1 – M3)    ──► Feeds on Microalgae + Artemia Nauplii Live Feed (3-4 days)
         │
         ▼
Post-Larvae (PL1 – PL15) ──► Feeds on Artemia + Formulated Micro-diets (Commercial: PL10-PL15)
         │
         ▼
Harvesting & Packing     ──► 100% PCR Tested, Oxygenated Bags, Insulated Thermocol Boxes
```

### 2. Water Quality Target Parameters
| Parameter | Optimal Range | Biological Significance | Corrective Action on Anomaly |
| :--- | :--- | :--- | :--- |
| **Temperature** | 28–30°C | Regulates metabolic and molting rates | Regulate water heaters / chillers |
| **Salinity** | 28–35 ppt | Controls osmotic regulation in larvae | Adjust source seawater blending |
| **pH** | 7.8–8.3 | Prevents acid-base stress | Check alkalinity; gentle aeration |
| **Dissolved Oxygen (DO)** | > 5.0 mg/L | Essential for larval respiration | Activate emergency blowers / backup power |
| **Total Ammonia (TAN)** | < 0.1 mg/L | Toxic to delicate larval tissues | Bottom siphoning + water exchange |
| **Nitrite (NO2-)** | < 0.05 mg/L | Inhibits oxygen binding | Increase biofiltration + exchange |
| **Alkalinity** | 100–150 mg/L | Buffers pH fluctuations | Dose sodium bicarbonate as CaCO3 |

### 3. Production Math & Formulas
$$\text{Total Water Volume (L)} = \text{Tanks} \times \text{Volume per Tank (L)}$$
$$\text{Initial Nauplii Stocked} = \text{Total Volume (L)} \times \text{Stocking Density (Nauplii/L)}$$
$$\text{Estimated Post-Larvae Output} = \text{Initial Nauplii} \times \left(\frac{\text{Survival Rate \%}}{100}\right)$$
*Example:* 10 tanks of 20,000 L stocked at 100 nauplii/L with 60% survival yields **12 Million PL**.

### 4. Coastal Andhra Pradesh Industry & Statutory Regulations
- **Core Aquaculture Hubs**: East Godavari, West Godavari, Konaseema, Krishna, Bapatla, Nellore, Prakasam.
- **Coastal Aquaculture Authority (CAA)**: Mandatory regulatory registration, environmental effluent treatment (ETP), and biosecurity guidelines.
- **MPEDA**: Quality standards and export verification support.

---

## Quick Start & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/eswar0533/Hatchery_management_system.git
cd Hatchery_management_system
```

### 2. Run the Unified Interactive Agent CLI (No Setup Needed!)
```bash
python agent.py
```
Or query directly from the command line:
```bash
python agent.py "What is the feeding schedule for Mysis larvae?"
```

### 3. Optional: Install Full Dependencies & Set API Key
```bash
pip install -r requirements.txt

# Windows PowerShell
$env:agent1 = "your_groq_api_key_here"

# Linux / macOS
export agent1="your_groq_api_key_here"
```

### 4. Run Daily Modules Individually
```bash
python day1/task1.py    # Baseline Hatchery Assistant
python day2/task2.py    # Bilingual Assistant with Catalog & Tools
python day3/task3.py    # LangChain LCEL & Automated Regression Suite
python day4/task4.py    # Pydantic Tools & Database Persistence
python day5/task5.py    # ChromaDB RAG & Multi-Tenant Memory
python day6/task6.py    # Full Multi-Agent Router Workflow
python day7/task7.py    # Day 7 Owner Approval Graph (3 Scenarios)
python day7/app.py      # Day 7 Interactive Owner Approval CLI
python app.py           # Full Working Web Prototype (All Day 1-7 Features)
```
