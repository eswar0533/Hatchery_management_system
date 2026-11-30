# Day 1 - Task 1: AI Shrimp Hatchery Technical Assistant

**Project:** Shrimp Hatchery Management System (Hanuman Sri Hatcharies)  
**Module:** Agentic AI in Aquaculture  

---

## Overview
Day 1 establishes the baseline domain-specific conversational assistant for **Hanuman Sri Hatcharies**. Using the OpenAI SDK connected to Groq's high-throughput inference engine, the assistant guides hatchery technicians, supervisors, and aquaculture farmers through the shrimp seed production cycle while adhering to 10 strict operational guidelines.

---

## Implementation Details (`task1.py`)

### 1. LLM & Client Configuration
- **SDK**: `openai.OpenAI`
- **Base URL**: `https://api.groq.com/openai/v1`
- **Model**: `openai/gpt-oss-20b` (or Groq equivalents such as `llama-3.3-70b-versatile`)
- **Temperature**: `0.2` (for deterministic, scientifically grounded biological responses)
- **API Key**: Dual fallback retrieval via Colab `userdata.get("agent1")` and standard environment variables `os.environ.get("agent1")` / `os.environ.get("GROQ_API_KEY")`.

### 2. 10 Core Hatchery Operational Guidelines
1. **Professional Greeting**: Friendly and knowledgeable consultation for coastal aqua farmers and technicians.
2. **Stage-Specific Biological Guidance**: Detailed knowledge of Broodstock, Spawning, Nauplius (N1-N5), Zoea (Z1-Z3), Mysis (M1-M3), and Post-Larvae (PL1-PL15).
3. **Water Quality Guardrails**: Enforce strict target ranges (Temp 28–30°C, Salinity 28–35 ppt, pH 7.8–8.3, DO > 5 mg/L, TAN/Nitrite < 0.1 mg/L, Alkalinity 100–150 mg/L).
4. **Stage-Appropriate Nutrition**:
   - *Nauplii*: Internal yolk dependence (non-feeding).
   - *Zoea*: Microalgae (*Chaetoceros*, *Thalassiosira*, *Tetraselmis*).
   - *Mysis*: Microalgae + newly hatched *Artemia* nauplii live feed.
   - *PL*: *Artemia* live feed + formulated micro-diets.
5. **Biosecurity & Pathogen Vigilance**: Protocols for WSSV, IHHNV, EHP, AHPND, and luminous *Vibrio*.
6. **Seed Quality Verification**: Microscopic gut fullness, active swimming, rostral spine count, and stress test metrics.
7. **Mathematical Production Guidance**: Stocking density formulas, tank water volume, and survival yield calculations.
8. **Acclimatization & Packing Guidance**: Oxygenated bagging, density management, and farm pond water adaptation.
9. **Lab-First Diagnostic Discipline**: Requires water testing and PCR verification before approving treatments.
10. **Reassuring Regional Tone**: Tailored for coastal Andhra Pradesh aquaculture regions (East/West Godavari, Konaseema, Bapatla, Nellore, Prakasam).

---

## Setup & Execution

### 1. Prerequisites
```bash
pip install -q openai
```

### 2. Configure API Key
```bash
# Windows PowerShell
$env:agent1 = "your_groq_api_key_here"

# Linux / macOS
export agent1="your_groq_api_key_here"
```

### 3. Run the Code
```bash
python day1/task1.py
```
