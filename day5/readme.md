# Day 5 · Memory and RAG in Hatchery Operations

**Project:** Shrimp Hatchery Management System (Hanuman Sri Hatcharies)  
**Module:** Agentic AI in Aquaculture  

---

## Overview
Day 5 introduces **Retrieval-Augmented Generation (RAG)** and **Stateful Multi-Tenant Session Routing**:
1. **ChromaDB Vector Store**: Indexes 16 comprehensive Hatchery Standard Operating Procedures (SOPs) covering water treatment sequences, SPF broodstock quarantine, stage feeding regimes (microalgae to Artemia), biosecurity pathogen testing (WSSV, EHP, AHPND, Vibrio), stress test protocols (salinity and formalin), emergency power failovers, and Coastal Aquaculture Authority (CAA) legal mandates.
2. **Deterministic Retrieval Tool (`search_hatchery_sops`)**: Performs semantic similarity searches to ground responses, eliminating LLM hallucinations.
3. **Multi-Tenant Memory via LangGraph `InMemorySaver`**: Isolates conversation state across independent `thread_id` sessions (`technician_tank_A1`, `lab_officer_02`, `supervisor_etp`).
4. **Safety Fallback**: Strictly detects and politely refuses off-domain inquiries (e.g. general chit-chat, unrelated programming, sports) to maintain enterprise-grade focus.
5. **5-Question Automated Regression Suite**: Tests factual retrieval, conversational continuity, pathogen accuracy, and safety boundaries.

---

## The Three Tiers of Memory in Aquaculture Management

| Memory Layer | Lifespan | Scope | Real-World Hatchery Analogy | System Implementation |
| :--- | :--- | :--- | :--- | :--- |
| **Short-term Memory** | Single session | Current conversation turn | Shift technician's clipboard | `InMemorySaver` + `thread_id` |
| **Long-term Memory** | Weeks / Batches | Historical customer & tank logs | Batch production register | Persistent JSON / Google Sheets |
| **Semantic Knowledge (RAG)** | Permanent until updated | Hatchery technical SOPs | Official Hatchery SOP Manual | ChromaDB Vector Store (`hatchery_sops`) |

---

## Multi-Tenant Session Routing

```
Incoming Request (thread_id: "technician_tank_A1")
                  │
                  ▼
         LangGraph Checkpointer
       (InMemorySaver State Router)
                  │
                  ├── Session state loaded for "technician_tank_A1"
                  ▼
       ReAct Agent Execution Loop
                  │
                  ├── Calls search_hatchery_sops(query)
                  │     └─► Queries ChromaDB Vector Database
                  └── Calls evaluate_water_safety(...)
                  ▼
       Generates Factual Grounded Reply
```

---

## Running the Code

```bash
python day5/task5.py
```
