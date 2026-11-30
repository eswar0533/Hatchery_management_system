# Day 4 · Tools, Structured Output, and Persistence

**Project:** Shrimp Hatchery Management System (Hanuman Sri Hatcharies)  
**Module:** Agentic AI in Aquaculture  

---

## Overview
Day 4 equips the AI Hatchery Specialist with **tools ("hands")** to interact with real-world databases and perform deterministic operations:
1. **LangChain `@tool` Decorators**: Inspecting signatures and generating type-safe JSON schemas.
2. **Deterministic Biological & Mathematical Logic**:
   - `get_species_profile`: Biological attributes and pricing.
   - `calculate_batch_production`: Water volume, stocking density, and survival calculation math.
   - `evaluate_water_parameters`: Parameter anomaly detection (critical DO depletion, ammonia spikes).
   - `record_seed_booking`: Seed reservation and batch logging.
3. **Structured Output Extraction with Pydantic**: Translating raw farmer inquiries into validated `SeedEnquiry` objects with `Literal` validation for coastal Andhra Pradesh districts.
4. **Dual Persistence Architecture**: Real-time cloud sync with Google Sheets via `gspread` alongside resilient local JSON file storage (`hatchery_records.json`).
5. **14 Operational Rules**: Enforcing customer confirmation, biosecurity PCR disclaimers, and mandatory acclimatization advice.

---

## Tool Calling Architecture

```
User Message ("I need 4 lakhs Vannamei PL12 in Bapatla...")
                     │
                     ▼
           LLM Structured Extractor
        with_structured_output(SeedEnquiry)
                     │
                     ▼
             SeedEnquiry Object
       (Validated Pydantic Schema)
                     │
                     ▼
┌──────────────────────────────────────────────┐
│ Tool: record_seed_booking                    │
│   ├── Generates Booking ID: HS-YYMMDDHHMM   │
│   ├── Appends to Google Sheet (if authed)    │
│   └── Appends to hatchery_records.json       │
└──────────────────────────────────────────────┘
```

---

## Running the Code

```bash
python day4/task4.py
```
