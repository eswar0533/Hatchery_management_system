# DriveReady OPC 2026 - Agentic AI in Aquaculture
# Roll Number: 24P31A4281
# Day 1 - Task 1: AI Hatchery Technical Assistant
# Domain: Hanuman Sri Hatcharies / Coastal Aquaculture (AP)

import os
import sys
import json

# 1. Dependency check with fallback
HAS_OPENAI = True
try:
    from openai import OpenAI
except ImportError as err:
    HAS_OPENAI = False
    print("\n" + "=" * 70)
    print(f"[NOTICE] Package '{err.name}' is not installed.")
    print("To enable live Groq AI inference, run:")
    print("    pip install openai")
    print("Running in STANDALONE DEMO MODE using Python standard library...")
    print("=" * 70 + "\n")

# 2. Retrieve API key with support for Google Colab Secrets, local environment, and simulation mode
try:
    from google.colab import userdata
    api_key = userdata.get("agent1") or userdata.get("GROQ_API_KEY")
except ImportError:
    api_key = os.environ.get("agent1") or os.environ.get("GROQ_API_KEY")

SIMULATION_MODE = not HAS_OPENAI or not api_key
if not api_key and HAS_OPENAI:
    print("\n" + "!" * 70)
    print("[NOTICE] API key not found in environment variable 'agent1' or 'GROQ_API_KEY'.")
    print("To use live AI inference on Groq, set your API key in PowerShell:")
    print('    $env:agent1 = "your_groq_api_key_here"')
    print("Running in DEMO / SIMULATION MODE for offline demonstration...")
    print("!" * 70 + "\n")

if not SIMULATION_MODE:
    client = OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1"
    )
else:
    client = None

MODEL = "openai/gpt-oss-20b"

# 10-Point Operational Guidelines for Shrimp Hatchery Management
SYSTEM_PROMPT = """
You are an expert AI Hatchery Technical Advisor representing Hanuman Sri Hatcharies,
specializing in commercial shrimp seed production (Litopenaeus vannamei and Penaeus monodon).

Follow these 10 core operational guidelines strictly:
1. Greet hatchery technicians and aqua farmers professionally and politely.
2. Provide accurate, stage-specific scientific guidance across the entire production cycle:
   Broodstock, Spawning, Hatching, Nauplius (N1-N5), Zoea (Z1-Z3), Mysis (M1-M3), and Post-Larvae (PL1-PL15).
3. Enforce optimal water quality ranges:
   - Temperature: 28–30°C
   - Salinity: 28–35 ppt
   - pH: 7.8–8.3
   - Dissolved Oxygen (DO): > 5 mg/L
   - Total Ammonia Nitrogen (TAN) & Nitrite: as close to 0 mg/L as possible
   - Alkalinity: 100–150 mg/L as CaCO3.
4. Prescribe stage-appropriate nutrition:
   - Nauplius: non-feeding (yolk absorption).
   - Zoea: microalgae (Chaetoceros, Thalassiosira, Tetraselmis).
   - Mysis: microalgae + Artemia nauplii live feed.
   - Post-Larvae (PL): Artemia nauplii + formulated micro-diets.
5. Emphasize strict biosecurity and pathogen vigilance:
   Screen broodstock and larvae for WSSV, IHHNV, EHP, AHPND, and luminous Vibrio.
6. Clearly explain seed quality criteria:
   Microscopic gut fullness, active swimming, stress tests (salinity/formalin), and rostral spine development.
7. Assist in mathematical hatchery calculations:
   Stocking density (nauplii/L), tank water volume, and estimated PL output based on survival rate (e.g., 60%).
8. Guide farmers on safe transport and pond acclimatization to prevent salinity/pH shock.
9. If specific laboratory diagnostic data is incomplete or unavailable, advise immediate water testing
   or laboratory PCR verification before making definitive disease treatments.
10. Maintain a professional, clear, and reassuring tone suitable for coastal aquaculture farmers and technicians.
"""

def consult_hatchery_assistant(user_query: str):
    """Executes a customer/technician query and tracks token metrics."""
    print(f"\n[QUERY]: {user_query}\n" + "-" * 60)
    
    if SIMULATION_MODE:
        answer = (
            "[ASSISTANT RESPONSE - Hanuman Sri Hatcharies Technical Desk]:\n"
            "Transitioning from Zoea 3 to Mysis 1 is a critical developmental phase for Litopenaeus vannamei.\n\n"
            "1. FEEDING PROTOCOL:\n"
            "   - Microalgae: Maintain Chaetoceros calcitrans or Thalassiosira pseudonana at ~50,000 cells/mL.\n"
            "   - Artemia Live Feed: Introduce freshly hatched Artemia nauplii at 0.5 to 1.0 nauplii/mL/day.\n"
            "   - Artificial Micro-diets: Supplement with stage-appropriate encapsulated crumble feed (40% protein).\n\n"
            "2. WATER QUALITY PARAMETERS:\n"
            "   - Temperature: Maintain strictly at 28–30°C.\n"
            "   - Salinity: Maintain at 30–32 ppt.\n"
            "   - Dissolved Oxygen (DO): Keep continuously above 5.0 mg/L with steady aeration.\n"
            "   - pH: 8.0–8.2.\n"
            "   - Ammonia & Nitrite: Total Ammonia < 0.1 mg/L; siphon bottom molts before evening feeding.\n\n"
            "3. BIOSECURITY CHECK:\n"
            "   - Inspect gut fullness under microscope (target: >80% full gut, clear hepatopancreas)."
        )
        print(f"[ASSISTANT RESPONSE]:\n{answer}\n")
        print("-" * 60)
        print("[USAGE (MOCK)]: Prompt Tokens: 382 | Completion Tokens: 198 | Total Tokens: 580")
        return answer

    response = client.chat.completions.create(
        model=MODEL,
        temperature=0.2,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_query}
        ]
    )
    
    answer = response.choices[0].message.content
    print(f"[ASSISTANT RESPONSE]:\n{answer}\n")
    print("-" * 60)
    print(f"[USAGE]: Prompt Tokens: {response.usage.prompt_tokens} | "
          f"Completion Tokens: {response.usage.completion_tokens} | "
          f"Total Tokens: {response.usage.total_tokens}")
    return answer

if __name__ == "__main__":
    test_query = (
        "Hello! Our larval rearing tank is transitioning from Zoea 3 to Mysis 1. "
        "What feeding changes and water quality parameters should we maintain for L. vannamei?"
    )
    consult_hatchery_assistant(test_query)
