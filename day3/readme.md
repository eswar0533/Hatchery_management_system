# Day 3 · Your First Agent & LangChain in Aquaculture

**Project:** Shrimp Hatchery Management System (Hanuman Sri Hatcharies)  
**Module:** Agentic AI in Aquaculture  

---

## Overview
Day 3 transitions the architecture from raw OpenAI API calls to **LangChain and LCEL (LangChain Expression Language)**. We explore:
1. **Chatbot vs. Agent**: Understanding the 4 essential pillars: **Brain**, **Instructions**, **Tools**, and **Memory**.
2. **ReAct Loop Foundations**: Reasoning and Acting cycles for biological diagnostics.
3. **LCEL Composition**: Building declarative pipelines (`prompt | llm | StrOutputParser()`).
4. **Conversational Memory via `MessagesPlaceholder("history")`**: Maintaining context without manual array splicing.
5. **Automated Regression Test Suite (`tests.csv`)**: Measuring quantitative pass rates across 6 core aquaculture operational domains:
   - Water Quality targets
   - Larval Nutrition & feeding transitions
   - Artemia & microalgae regimes
   - Production mathematical calculations
   - Pathogen biosecurity screening
   - Indian aquaculture regulatory compliance (CAA & MPEDA).

---

## The Four Pillars of Agentic AI in Hatchery Operations

| Pillar | Role | Hatchery Analogy | Implementation |
| :--- | :--- | :--- | :--- |
| **Brain** | LLM Inference & reasoning engine | Hatchery Manager deciding actions | `ChatGroq(model="openai/gpt-oss-20b")` |
| **Instructions** | System prompts, domain SOPs & rules | Official Hatchery SOP manual | `ChatPromptTemplate` |
| **Memory** | State tracking over conversation turns | Lab daily logbook & shift notes | `MessagesPlaceholder("history")` |
| **Tools** | Hands that execute deterministic logic | Lab sensors, calculators & registers | Python functions & APIs |

---

## Automated Regression Testing Workflow

```
tests.csv (Ground Truth Queries & Expected Keywords)
                      │
                      ▼
            LCEL Execution Engine
                      │
                      ▼
     Factual Keyword Assertion & Scoring
                      │
                      ▼
  Quantitative Metric Report (e.g., 6/6 PASSED - 100%)
```

---

## Running the Evaluation & Demo

```bash
python day3/task3.py
```
