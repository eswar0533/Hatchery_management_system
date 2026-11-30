# Day 2 - Task 2: Multi-Turn Hatchery Assistant with Species Catalog & Tools

**Project:** Shrimp Hatchery Management System (Hanuman Sri Hatcharies)  
**Module:** Agentic AI in Aquaculture  

---

## Overview
Day 2 advances the assistant from a single-query responder to a **stateful multi-turn conversational system**. It introduces:
1. **Domain Catalogs**: Structured specifications for *Litopenaeus vannamei* and *Penaeus monodon*.
2. **Four-Part Prompt Architecture**: Strict isolation of `ROLE`, `FACTS`, `RULES`, and `FORMAT`.
3. **Bilingual Support (English & Telugu)**: Dynamic language switching tailored for aqua farmers and hatchery technicians across coastal Andhra Pradesh (Konaseema, Nellore, Bapatla, Godavari districts).
4. **Tool Instrumentation (`@log_call`)**: Execution tracing for parameter evaluation functions.
5. **Sliding Window Memory**: Bounded conversation context (`MAX_TURNS = 8`) preventing context overflow and token bloat.
6. **Graceful Exception Handling**: Resilience against `RateLimitError`, `AuthenticationError`, and `APIConnectionError`.

---

## System Architecture

```
User Query (English / Telugu)
          │
          ▼
┌──────────────────────────────────────────────┐
│ HatcheryChatbot (Sliding Context Window)     │
│   ├── System Prompt (Role, Facts, Rules)     │
│   ├── Species Catalog (Vannamei / Monodon)   │
│   └── Water Parameter Safety Guardrails      │
└──────────────────────┬───────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────┐
│ Tool Tracing (@log_call)                     │
│   ├── get_species_details()                  │
│   └── check_water_quality()                  │
└──────────────────────┬───────────────────────┘
                       │
                       ▼
           OpenAI / Groq LLM Inference
                       │
                       ▼
Formatted Response + Biosecurity Recommendations
```

---

## Running the Script

```bash
python day2/task2.py
```
