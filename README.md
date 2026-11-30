<<<<<<< HEAD
# Shrimp Hatchery Management System 🦐
### Agentic AI Architecture for Commercial Shrimp & Prawn Hatcheries
**Focus Enterprise:** Hanuman Sri Hatcharies | Coastal Andhra Pradesh, India

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![LangChain](https://img.shields.io/badge/LangChain-LCEL-green.svg)](https://python.langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-orange.svg)](https://langchain-ai.github.io/langgraph/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG-purple.svg)](https://www.trychroma.com/)
[![Compliance](https://img.shields.io/badge/CAA%20%26%20MPEDA-Compliant-brightgreen.svg)](http://www.caa.gov.in/)

---

## Overview

A shrimp hatchery is a specialized aquaculture facility where shrimp are bred, eggs are hatched, larvae are reared, and healthy, disease-free shrimp seeds (post-larvae) are produced for commercial shrimp farmers.

This repository implements a production-grade, 6-module **Agentic AI Hatchery Management System** modeled after the hands-on engineering pattern of the `DriveReady OPC 2026` framework. It automates technical laboratory monitoring, water quality parameter enforcement, larval feeding transitions (algae, Artemia, artificial diets), batch yield calculations, biosecurity compliance (WSSV, EHP, AHPND), customer bookings, and multi-department workflow routing.

---

## Repository Structure

```
Hatchery_management_system/
├── day1/
│   ├── task1.py                 # AI Hatchery Technical Assistant (OpenAI/Groq client, 10 Core Hatchery Guidelines)
│   └── README.md                # Day 1 overview, operational guidelines & token tracking
├── day2/
│   ├── task2.py                 # Multi-Turn Assistant with Species Catalog, Water Checks & Bilingual (English & Telugu)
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
├── .env.example                 # Environment variable templates
├── .gitignore                   # Standard Python Git ignore rules
├── requirements.txt             # Project dependencies
└── README.md                    # Master documentation & technical guide
```

---

## Daily Modules Overview

### [Day 1 - Task 1: AI Hatchery Technical Assistant](./day1)
- Connects to high-throughput Groq inference (`openai/gpt-oss-20b`) via the OpenAI SDK.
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
- Automated quantitative regression suite (`tests.csv`) evaluating factual pass rates across water parameters, stages, biosecurity, and Indian regulations.

### [Day 4 - Task 4: Tools, Structured Output & Record Persistence](./day4)
- LangChain `@tool` decorators: `get_species_profile`, `calculate_batch_production`, `evaluate_water_parameters`, and `record_seed_booking`.
- Type-safe schema validation with **Pydantic** (`SeedEnquiry` with `Literal` fields for AP coastal districts).
- Dual persistence: real-time cloud append to **Google Sheets** (`gspread`) and local fallback persistence (`hatchery_records.json`).
- 14-rule operational prompt enforcing customer confirmation and mandatory PCR screening disclaimers.

### [Day 5 - Task 5: RAG with ChromaDB & Multi-Tenant Memory](./day5)
- Embedded **ChromaDB** vector database indexing 16 official Hatchery Standard Operating Procedures (SOPs).
- Custom `@tool` `search_hatchery_sops` providing grounded semantic search across water treatment, feeding regimes, stress tests, and disease protocols.
- Multi-tenant state isolation using **LangGraph** `InMemorySaver` and `thread_id` session routing (`technician_tank_A1`, `lab_officer_02`).
- Safety fallback boundary enforcing polite refusal for questions outside aquaculture.
- 5-question automated policy regression test suite.

### [Day 6 - Task 6: Multi-Agent Router Workflow with LangGraph](./day6)
- Transitions from a single agent to a **Level 3 Multi-Agent Architecture**.
- Central deterministic router built with **LangGraph** (`StateGraph`, `START`, `END`, conditional routing).
- Shared `HatcheryState` schema passing state across specialized departments.
- Separation of concerns across 3 specialist agents:
  1. `operations_agent`: Larval stages (N1-N5, Z1-Z3, M1-M3, PL1-PL15), feeding cell counts, and yield math.
  2. `water_and_lab_agent`: Water parameter diagnostics (DO, ammonia, pH), biosecurity, and PCR screening (WSSV, EHP, AHPND).
  3. `sales_agent`: Seed pricing, logistics for AP districts, packing density, and booking registration.
- Step-by-step streaming execution (`graph.stream`) and Mermaid visual diagrams.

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

### 1. Clone the Target Repository
```bash
git clone https://github.com/eswar0533/Hatchery_management_system.git
cd Hatchery_management_system
```

### 2. Create Virtual Environment & Install Dependencies
```bash
python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure API Credentials
```bash
cp .env.example .env
# Windows PowerShell
$env:agent1 = "your_groq_api_key_here"
# Linux / macOS
export agent1="your_groq_api_key_here"
```

### 4. Run Any Daily Module
```bash
python day1/task1.py    # Baseline Hatchery Assistant
python day2/task2.py    # Bilingual Assistant with Catalog & Tools
python day3/task3.py    # LangChain LCEL & Automated Regression Suite
python day4/task4.py    # Pydantic Tools & Database Persistence
python day5/task5.py    # ChromaDB RAG & Multi-Tenant Memory
python day6/task6.py    # Full Multi-Agent Router Workflow
```

---

## Adding this System into GitHub

To push this complete structure into your GitHub repository `eswar0533/Hatchery_management_system`:

```bash
git init
git add .
git commit -m "feat: complete shrimp hatchery management system matching DriveReady agentic architecture"
git branch -M main
git remote add origin https://github.com/eswar0533/Hatchery_management_system.git
git push -u origin main
```
=======
# Hatchery_management_system
>>>>>>> acfa035ab5f2ab57e2bb275bd5897326c33abc9c
