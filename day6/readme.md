# Day 6 · Workflows, Planning, and LangGraph Multi-Agent Architecture

**Project:** Shrimp Hatchery Management System (Hanuman Sri Hatcharies)  
**Module:** Agentic AI in Aquaculture  

---

## Overview
Day 6 represents the pinnacle of **Level 3 Agentic AI**: transitioning from a single monolithic agent to a **Multi-Agent Router Workflow** built with **LangGraph**.

A modern commercial hatchery like **Hanuman Sri Hatcharies** is divided into specialized departments (Larval Operations, Water Quality & Lab, Sales & Logistics). Rather than overloading one single prompt with conflicting tools and responsibilities, our architecture uses:
1. **Deterministic Outside Workflow**: A fixed StateGraph coordinating intent classification and routing.
2. **Specialist Agents on the Inside**: Dedicated agents armed with narrow, domain-scoped tools.
3. **Structured State Passing (`HatcheryState`)**: Centralized job ticket shared across all nodes.
4. **Step-by-Step Observability (`graph.stream`)**: Real-time streaming of state transitions for operational debugging.

---

## Architecture Diagram (Mermaid)

```mermaid
flowchart TD
    START([Incoming Query]) --> Classify[Node: Intent Classifier]
    
    Classify -->|intent == 'operations'| Operations[Specialist: Operations & Larval Agent]
    Classify -->|intent == 'water_and_lab'| Lab[Specialist: Water Quality & Lab Agent]
    Classify -->|intent == 'sales'| Sales[Specialist: Sales & Logistics Agent]
    Classify -->|intent == 'general'| General[Handler: Information Desk]
    
    Operations --> END([Final Synthesized Response])
    Lab --> END
    Sales --> END
    General --> END

    subgraph Operations Tools
        Operations --- T1[get_stage_feeding_regime]
        Operations --- T2[calculate_batch_math]
    end

    subgraph Lab Tools
        Lab --- T3[check_water_parameters]
        Lab --- T4[get_disease_biosecurity_sop]
    end

    subgraph Sales Tools
        Sales --- T5[get_seed_pricing_and_delivery]
        Sales --- T6[log_provisional_booking]
    end
```

---

## Specialist Agent Division of Responsibilities

| Specialist Agent | Assigned Department | Scoped Tools | Primary Focus |
| :--- | :--- | :--- | :--- |
| **`operations_agent`** | Larval Rearing & Production | `get_stage_feeding_regime`, `calculate_batch_math` | Nauplii to PL stages, microalgae cell counts, Artemia feeds, stocking & survival formulas |
| **`water_and_lab_agent`** | Quality Control & PCR Laboratory | `check_water_parameters`, `get_disease_biosecurity_sop` | DO, ammonia, pH, salinity anomalies, WSSV/EHP/AHPND protocols, stress tests |
| **`sales_agent`** | Customer Relations & Logistics | `get_seed_pricing_and_delivery`, `log_provisional_booking` | Pricing per 1,000 PL, Andhra Pradesh districts dispatch, packing density, bookings |
| **`general_handler`** | Information Desk | Pure lightweight prompt | Company overview, operating hours, polite greetings |

---

## Running the Multi-Agent System

```bash
python day6/task6.py
```
