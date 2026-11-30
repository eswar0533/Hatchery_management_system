# Shrimp Hatchery Management System - Agentic AI
# Day 1 - Task 1: AI Hatchery Technical Assistant
# Domain: Hanuman Sri Hatcharies / Coastal Aquaculture (AP)

import os
import json
from openai import OpenAI

# Retrieve API key with support for both Google Colab Secrets and local environment
try:
    from google.colab import userdata
    api_key = userdata.get("agent1") or userdata.get("GROQ_API_KEY")
except ImportError:
    api_key = os.environ.get("agent1") or os.environ.get("GROQ_API_KEY")

if not api_key:
    raise ValueError("API key not found. Please set 'agent1' or 'GROQ_API_KEY' in your environment or Colab secrets.")

# Initialize client pointing to Groq inference
client = OpenAI(
    api_key=api_key,
    base_url="https://api.groq.com/openai/v1"
)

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
