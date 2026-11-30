# Shrimp Hatchery Management System - Agentic AI
# Day 2 - Task 2: Multi-Turn Hatchery Assistant with Species Catalog & Tools
# Domain: Hanuman Sri Hatcharies / Coastal Aquaculture (AP)

import os
import sys
import json
import functools

# 1. Dependency check
try:
    from openai import OpenAI, RateLimitError, AuthenticationError, APIConnectionError
except ImportError:
    print("\n" + "=" * 70)
    print("[ERROR] Required package 'openai' is not installed.")
    print("Please install the dependencies by running:")
    print("    pip install openai")
    print("or install all project dependencies with:")
    print("    pip install -r requirements.txt")
    print("=" * 70 + "\n")
    sys.exit(1)

# 2. Retrieve API key with support for Google Colab Secrets, local environment, and simulation mode
try:
    from google.colab import userdata
    api_key = userdata.get("agent1") or userdata.get("GROQ_API_KEY")
except ImportError:
    api_key = os.environ.get("agent1") or os.environ.get("GROQ_API_KEY")

SIMULATION_MODE = False
if not api_key:
    print("\n" + "!" * 70)
    print("[NOTICE] API key not found in environment variable 'agent1' or 'GROQ_API_KEY'.")
    print("To use live AI inference on Groq, set your API key in PowerShell:")
    print('    $env:agent1 = "your_groq_api_key_here"')
    print("Running in DEMO / SIMULATION MODE for offline demonstration...")
    print("!" * 70 + "\n")
    SIMULATION_MODE = True
    client = None
else:
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1"
    )

MODEL = "openai/gpt-oss-20b"

# ==============================================================================
# 1. HATCHERY DOMAIN CATALOG & PARAMETERS
# ==============================================================================

SPECIES_CATALOG = {
    "litopenaeus vannamei": {
        "common_name": "Whiteleg Shrimp",
        "telugu_name": "తెల్ల రొయ్య (వనామి)",
        "commercial_stage": "PL10 - PL12",
        "salinity_range": "28–35 ppt (Hatchery) / adaptable to 5–35 ppt (Farm)",
        "growth_characteristics": "Fast growth, high stocking density tolerance, SPF broodstock availability.",
        "indicative_seed_price": "₹350 – ₹450 per 1,000 PL (subject to PCR test batch)"
    },
    "penaeus monodon": {
        "common_name": "Black Tiger Shrimp",
        "telugu_name": "బ్లాక్ టైగర్ రొయ్య",
        "commercial_stage": "PL15",
        "salinity_range": "30–35 ppt (Hatchery) / 15–28 ppt (Farm)",
        "growth_characteristics": "Larger body size, premium export value, distinctive dark stripes.",
        "indicative_seed_price": "₹600 – ₹850 per 1,000 PL (subject to PCR test batch)"
    }
}

WATER_STANDARDS = {
    "temperature": {"target": "28–30°C", "min": 27.0, "max": 31.0, "unit": "°C"},
    "salinity": {"target": "28–35 ppt", "min": 28.0, "max": 35.0, "unit": "ppt"},
    "ph": {"target": "7.8–8.3", "min": 7.7, "max": 8.4, "unit": ""},
    "dissolved_oxygen": {"target": "> 5.0 mg/L", "min": 5.0, "max": 9.0, "unit": "mg/L"},
    "ammonia": {"target": "< 0.1 mg/L", "min": 0.0, "max": 0.1, "unit": "mg/L"},
    "alkalinity": {"target": "100–150 mg/L as CaCO3", "min": 100.0, "max": 160.0, "unit": "mg/L"}
}

# ==============================================================================
# 2. LOGGING DECORATOR & TOOL FUNCTIONS
# ==============================================================================

def log_call(func):
    """Decorator to trace function execution with input arguments and outputs."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(f"\n[TOOL TRACE] Calling '{func.__name__}' with args={args}, kwargs={kwargs}")
        result = func(*args, **kwargs)
        print(f"[TOOL TRACE] '{func.__name__}' returned: {result}\n")
        return result
    return wrapper

@log_call
def get_species_details(species_name: str) -> str:
    """Retrieve biological and commercial seed details for a shrimp species."""
    key = species_name.strip().lower()
    for name, data in SPECIES_CATALOG.items():
        if key in name or key in data["common_name"].lower() or key in data["telugu_name"]:
            return json.dumps(data, indent=2, ensure_ascii=False)
    return "Species not found. Supported species: Litopenaeus vannamei, Penaeus monodon."

@log_call
def check_water_quality(parameter: str, value: float) -> str:
    """Validate a measured water parameter against hatchery standards."""
    param_key = parameter.strip().lower()
    if param_key not in WATER_STANDARDS:
        return f"Unknown parameter '{parameter}'. Valid parameters: {list(WATER_STANDARDS.keys())}"
    
    std = WATER_STANDARDS[param_key]
    status = "OPTIMAL" if std["min"] <= value <= std["max"] else "ALERT: OUT OF RANGE"
    return (
        f"Parameter: {parameter.upper()} | Measured: {value} {std['unit']} | "
        f"Status: {status} | Target Range: {std['target']}"
    )

# ==============================================================================
# 3. FOUR-PART SYSTEM PROMPT (ROLE, FACTS, RULES, FORMAT)
# ==============================================================================

SYSTEM_PROMPT = f"""
ROLE:
You are an expert bilingual AI Technical Assistant representing Hanuman Sri Hatcharies,
specializing in shrimp hatchery management in coastal Andhra Pradesh.

FACTS:
1. Available Species Catalogue:
{json.dumps(SPECIES_CATALOG, indent=2, ensure_ascii=False)}

2. Water Quality Target Standards:
{json.dumps(WATER_STANDARDS, indent=2)}

RULES:
1. Provide accurate scientific and commercial shrimp hatchery information.
2. If the user writes or asks in Telugu (తెలుగు), respond in polite, natural Telugu with clear technical terms.
   If the user asks in English, respond in professional English.
3. Use the provided FACTS for species details, seed pricing, and water parameters. Never fabricate data.
4. When water parameters are discussed, strictly flag deviations that endanger larvae (e.g., DO < 5.0 mg/L or ammonia spikes).
5. Always remind farmers to verify PCR test certificates (WSSV, EHP, IHHNV) and perform pond water acclimatization before stocking.
6. When details are missing, ask relevant follow-up questions (e.g., larval stage, tank volume, or district in AP).

FORMAT:
Structure your answers with:
- Warm greeting and concise diagnosis/guidance.
- Bulleted parameters, feeding schedules, or action steps.
- Safety or biosecurity recommendations.
"""

# ==============================================================================
# 4. MULTI-TURN CONVERSATION MANAGER
# ==============================================================================

class HatcheryChatbot:
    def __init__(self, max_turns: int = 8):
        self.max_turns = max_turns
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]

    def chat(self, user_message: str) -> str:
        self.history.append({"role": "user", "content": user_message})

        if len(self.history) > (self.max_turns * 2 + 1):
            self.history = [self.history[0]] + self.history[-(self.max_turns * 2):]

        if SIMULATION_MODE:
            # Deterministic simulation responses based on intent
            low = user_message.lower()
            if "species" in low or "హనుమాన్" in low or "శ్రీ" in low:
                reply = (
                    "[SIMULATED ASSISTANT - English]:\n"
                    "At Hanuman Sri Hatcharies, we specialize in high-health, SPF seed for:\n"
                    "1. Litopenaeus vannamei (Whiteleg Shrimp) - Commercial dispatch at PL10–PL12.\n"
                    "2. Penaeus monodon (Black Tiger Shrimp) - Commercial dispatch at PL15.\n"
                    "All our batches undergo 100% nested PCR screening for WSSV, EHP, and AHPND."
                )
            elif "ధర" in low or "వనామి" in low or "కృష్ణా" in low:
                reply = (
                    "[SIMULATED ASSISTANT - Telugu (తెలుగు)]:\n"
                    "నమస్కారం! హనుమాన్ శ్రీ హేచరీస్ నుండి కృష్ణా జిల్లాలోని మీ రొయ్యల చెరువుకు స్వాగతం.\n"
                    "- వనామి (L. vannamei) PL10-PL12 సీడ్ ధర: ₹350 నుండి ₹450 వరకు ప్రతి 1,000 సీడ్స్‌కు (PCR నెగటివ్ సర్టిఫికెట్‌తో).\n"
                    "- సీడ్స్ ఆక్సిజన్ ప్యాకింగ్ ద్వారా థర్మోకోల్ బాక్సులలో సురక్షితంగా రవాణా చేయబడతాయి.\n"
                    "- చెరువులో సీడ్స్ వేసే ముందు 1-2 గంటల పాటు తప్పనిసరిగా నీటి ఉష్ణోగ్రత మరియు ఉప్పదనం (salinity) అనుకూలత (acclimatization) చేసుకోవాలి."
                )
            else:
                reply = (
                    "[SIMULATED ASSISTANT - Water Alert]:\n"
                    "CRITICAL WATER QUALITY ALERT for your Larval Rearing Tank:\n"
                    f"- Measured Temperature: 26°C (Target: 28–30°C) -> TOO LOW. Turn on tank heaters immediately to prevent metabolic slowdown.\n"
                    f"- Measured Dissolved Oxygen: 4.2 mg/L (Target: > 5.0 mg/L) -> DEFICIENT. Check aeration stones and switch on secondary blower immediately to prevent mortality."
                )
            self.history.append({"role": "assistant", "content": reply})
            return reply

        try:
            response = client.chat.completions.create(
                model=MODEL,
                temperature=0.25,
                messages=self.history
            )
            assistant_reply = response.choices[0].message.content
            self.history.append({"role": "assistant", "content": assistant_reply})
            return assistant_reply
        except RateLimitError:
            return "Error: API rate limit reached. Please wait a moment before trying again."
        except AuthenticationError:
            return "Error: Invalid API key. Please check your credentials."
        except APIConnectionError:
            return "Error: Connection to the AI inference server failed. Check your network."
        except Exception as e:
            return f"An unexpected error occurred: {str(e)}"

# ==============================================================================
# 5. EXECUTION & DEMONSTRATION
# ==============================================================================

if __name__ == "__main__":
    bot = HatcheryChatbot(max_turns=6)
    
    print("=" * 70)
    print("Hanuman Sri Hatcharies - Multi-Turn AI Technical Assistant")
    print("=" * 70)

    # Simulated multi-turn session
    turns = [
        "Hello! What shrimp species do you supply from Hanuman Sri Hatcharies?",
        "వనామి సీడ్ PL10 ధర ఎంత? మా చెరువు కృష్ణా జిల్లాలో ఉంది.",
        "Current water reading in our larval rearing tank: Temperature is 26°C and DO is 4.2 mg/L. Is this safe?"
    ]

    for turn in turns:
        print(f"\n[USER]: {turn}")
        reply = bot.chat(turn)
        print(f"[ASSISTANT]:\n{reply}\n" + "-" * 70)
