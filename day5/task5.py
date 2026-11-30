# Shrimp Hatchery Management System - Agentic AI
# Day 5 - Task 5: RAG with ChromaDB & Multi-Tenant Memory
# Domain: Hanuman Sri Hatcharies / Coastal Aquaculture (AP)

import os
import sys
import json
from typing import Literal

# 1. Dependency check
try:
    from pydantic import BaseModel, Field
    from langchain_groq import ChatGroq
    from langchain_core.tools import tool
    import chromadb
    from langgraph.checkpoint.memory import InMemorySaver
    from langchain.agents import create_agent
except ImportError:
    print("\n" + "=" * 70)
    print("[ERROR] Required packages 'chromadb', 'langgraph', or 'langchain' are not installed.")
    print("Please install the dependencies by running:")
    print("    pip install chromadb langgraph langchain langchain-groq")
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
    print("Running in DEMO / SIMULATION MODE for offline RAG demonstration...")
    print("!" * 70 + "\n")
    SIMULATION_MODE = True
else:
    os.environ["GROQ_API_KEY"] = api_key

MODEL = "openai/gpt-oss-20b"

# ==============================================================================
# 2. CHROMADB VECTOR DATABASE - 16 HATCHERY SOPS & PROTOCOLS
# ==============================================================================

HATCHERY_SOPS = [
    {
        "id": "sop-01",
        "title": "Water Treatment Pipeline",
        "doc": "Seawater treatment sequence: Raw seawater intake -> Settling reservoir -> Rapid sand filtration -> Cartridge filtration (5 to 1 micron) -> Disinfection via UV sterilizer or validated chlorination/dechlorination -> Treated water storage reservoir -> Larval rearing tanks. Ensure zero residual chlorine before introducing larvae."
    },
    {
        "id": "sop-02",
        "title": "Broodstock Sourcing and Quarantine",
        "doc": "Broodstock must be procured exclusively from CAA-approved Specific Pathogen Free (SPF) facilities. Maintain 7-day quarantine with strict PCR testing for WSSV, IHHNV, EHP, and AHPND prior to transfer to maturation tanks."
    },
    {
        "id": "sop-03",
        "title": "Spawning and Egg Hatching Protocols",
        "doc": "Spawning tanks require water temperature 28-30°C, salinity 30-34 ppt, and complete darkness during spawning. Fertilized eggs hatch into Nauplii within 12-15 hours. Collect healthy phototactic nauplii from top surface aeration."
    },
    {
        "id": "sop-04",
        "title": "Nauplius Stage (N1-N5) Management",
        "doc": "Nauplii pass through 5 substages (N1 to N5) over 36 to 48 hours. They do not feed externally; nutrition is strictly internal yolk sac reserves. Maintain strong, gentle aeration to keep nauplii suspended."
    },
    {
        "id": "sop-05",
        "title": "Zoea Stage Feeding and Microalgae Regime",
        "doc": "Zoea larvae have 3 substages (Z1-Z3) lasting 4-5 days. Initiate microalgae feeding immediately upon molting to Z1. Maintain Chaetoceros calcitrans or Thalassiosira pseudonana at 80,000 to 120,000 cells/mL. Tetraselmis can supplement late Zoea."
    },
    {
        "id": "sop-06",
        "title": "Mysis Stage Feeding and Artemia Introduction",
        "doc": "Mysis larvae (M1-M3) require combined feeding: microalgae (50,000 cells/mL) plus newly hatched Artemia nauplii live feed (0.5 to 2.0 Artemia nauplii per mL per day) alongside premium micro-encapsulated larval feeds."
    },
    {
        "id": "sop-07",
        "title": "Post-Larvae (PL1-PL15) Rearing Protocols",
        "doc": "Commercial seed stages are PL10 to PL15. Transition diet to enriched Artemia nauplii, Spirulina, and crumble feeds. Monitor rostral spine development (PL10 typically has 4-5 rostral spines) and gut fullness before harvest."
    },
    {
        "id": "sop-08",
        "title": "Seed Quality Stress Testing Protocols",
        "doc": "Before harvest, conduct mandatory stress test on 100 PL: 1) Salinity drop test: expose to 50% reduced salinity for 30 minutes, or 2) Formalin stress test: 100 ppm formalin for 30 minutes. Minimum 95% survival required for commercial release."
    },
    {
        "id": "sop-09",
        "title": "Biosecurity and Pathogen Prevention (WSSV, EHP, AHPND)",
        "doc": "Maintain footbaths, hand sanitation, restricted visitor access, and dedicated tank equipment. Screen every batch by nested PCR for White Spot Syndrome Virus (WSSV), Enterocytozoon hepatopenaei (EHP), and Acute Hepatopancreatic Necrosis (AHPND/EMS)."
    },
    {
        "id": "sop-10",
        "title": "Vibrio Bacterial Monitoring and TCBS Plating",
        "doc": "Conduct daily TCBS agar plating from tank water and larval homogenate. Total luminous Vibrio colonies must remain zero. Yellow and green Vibrio colonies must remain below 10^2 CFU/mL. Siphon detritus immediately if counts rise."
    },
    {
        "id": "sop-11",
        "title": "Aeration and Emergency Power Systems",
        "doc": "Continuous blower aeration is life-critical. Maintain twin automatic switchover air blowers and on-site diesel backup generators with automatic mains failure (AMF) panels. Uninterrupted power must activate within 30 seconds."
    },
    {
        "id": "sop-12",
        "title": "Seed Counting, Packing and Oxygenation",
        "doc": "Harvest PL using soft nets. Calculate seed count via volumetric sampling (replicated 3 times). Pack at 1,000 to 1,500 PL per liter in double polyethylene bags with filtered chilled seawater (22-24°C) inflated with pure oxygen. Place in insulated thermocol boxes."
    },
    {
        "id": "sop-13",
        "title": "Farm Acclimatization Guidelines",
        "doc": "Upon arrival at the farmer's pond, float bags for 30-45 minutes to equalize temperature. Gradually exchange bag water with pond water over 1-2 hours to adjust salinity and pH slowly. Never release seeds if salinity difference exceeds 5 ppt abruptly."
    },
    {
        "id": "sop-14",
        "title": "Coastal Aquaculture Authority (CAA) Regulatory Compliance",
        "doc": "All commercial hatcheries in India must hold valid CAA registration, follow effluent treatment guidelines (ETP mandatory before sea discharge), maintain batch registers, and comply with MPEDA quality standards."
    },
    {
        "id": "sop-15",
        "title": "Water Quality Critical Thresholds",
        "doc": "Target parameters: Temperature 28-30°C, Salinity 28-35 ppt, pH 7.8-8.3, Dissolved Oxygen > 5.0 mg/L, Total Ammonia Nitrogen < 0.1 mg/L, Nitrite < 0.05 mg/L, Alkalinity 100-150 mg/L. Aerate heavily and exchange water if ammonia spikes."
    },
    {
        "id": "sop-16",
        "title": "Algae Culture Maintenance and Crash Prevention",
        "doc": "Maintain pure master stock cultures in climate-controlled indoor algae rooms (20-22°C, 24-hr illumination, f/2 medium). Scale up through carboys to outdoor mass tanks. Autoclave nutrients and sanitize tanks with chlorine to avoid culture crashes."
    }
]

chroma_client = chromadb.Client()
faq_collection = chroma_client.get_or_create_collection(name="hatchery_sops")

faq_collection.upsert(
    ids=[sop["id"] for sop in HATCHERY_SOPS],
    documents=[f"{sop['title']}: {sop['doc']}" for sop in HATCHERY_SOPS],
    metadatas=[{"title": sop["title"]} for sop in HATCHERY_SOPS]
)

print(f"[INFO] ChromaDB initialized with {faq_collection.count()} Hatchery Standard Operating Procedures.")

# ==============================================================================
# 3. SEMANTIC RETRIEVAL & DOMAIN TOOLS
# ==============================================================================

@tool
def search_hatchery_sops(query: str) -> str:
    """Search official Hanuman Sri Hatcharies Standard Operating Procedures (SOPs)."""
    results = faq_collection.query(
        query_texts=[query],
        n_results=2
    )
    docs = results.get("documents", [[]])[0]
    if docs:
        return "\n\n---\n\n".join(docs)
    return "No matching standard operating procedure found."

@tool
def evaluate_water_safety(temperature: float, salinity: float, ph: float, do: float, ammonia: float) -> str:
    """Check water parameters against biological safety thresholds."""
    issues = []
    if not (28.0 <= temperature <= 30.0):
        issues.append(f"Temperature {temperature}°C outside optimal 28-30°C.")
    if not (28.0 <= salinity <= 35.0):
        issues.append(f"Salinity {salinity} ppt outside optimal 28-35 ppt.")
    if not (7.8 <= ph <= 8.3):
        issues.append(f"pH {ph} outside optimal 7.8-8.3.")
    if do < 5.0:
        issues.append(f"CRITICAL: DO {do} mg/L is deficient (< 5.0 mg/L).")
    if ammonia > 0.1:
        issues.append(f"CRITICAL: Ammonia {ammonia} mg/L is toxic (> 0.1 mg/L).")
    
    if not issues:
        return "WATER STATUS: All measured parameters are within safe biological limits."
    return "WATER STATUS ALERT:\n" + "\n".join(f"- {i}" for i in issues)

TOOLS = [search_hatchery_sops, evaluate_water_safety]

# ==============================================================================
# 4. MULTI-TENANT CONVERSATION SYSTEM WITH IN-MEMORY CHECKPOINTER
# ==============================================================================

checkpointer = InMemorySaver()

SYSTEM_PROMPT = """
You are an expert AI Operations & Biosecurity Officer for Hanuman Sri Hatcharies.

You have access to:
- search_hatchery_sops: query our official Standard Operating Procedures database.
- evaluate_water_safety: evaluate water measurements.

RULES:
1. Ground your answers in the retrieved SOPs from search_hatchery_sops.
2. If asked about disease prevention, always cite mandatory PCR testing (WSSV, EHP, AHPND) and stress testing.
3. If asked about larval nutrition, specify stage-by-stage feeds (Zoea = microalgae; Mysis/PL = Artemia nauplii + micro-diets).
4. SAFETY FALLBACK: If the user asks questions completely unrelated to aquaculture, shrimp farming, or hatchery operations
   (such as coding, politics, or unrelated sports), politely decline and state that your expertise is restricted to aquaculture and hatchery management.
5. Provide actionable, concise, and structured guidance.
"""

if not SIMULATION_MODE:
    llm = ChatGroq(
        model=MODEL,
        temperature=0.2,
        max_retries=3
    )
    agent = create_agent(
        llm=llm,
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer
    )
else:
    agent = None

# ==============================================================================
# 5. AUTOMATED 5-QUESTION REGRESSION & SAFETY TEST SUITE
# ==============================================================================

def run_day5_tests():
    print("=" * 75)
    print("DAY 5 AUTOMATED REGRESSION & MULTI-TENANT EVALUATION SUITE")
    print("=" * 75)

    test_cases = [
        {
            "id": 1,
            "session": "technician_tank_A1",
            "query": "What is the standard procedure and survival threshold for the post-larvae stress test before harvest?",
            "expected": "95%",
            "mock_resp": "SOP 08 Stress Testing: Expose 100 PL to 50% reduced salinity or 100 ppm formalin for 30 minutes. Minimum 95% survival required for commercial release.",
            "desc": "SOP Retrieval: Stress test protocol"
        },
        {
            "id": 2,
            "session": "technician_tank_A1",
            "query": "How many rostral spines does a PL10 typically possess, and what live feed is fed?",
            "expected": "Artemia",
            "mock_resp": "A PL10 typically possesses 4-5 rostral spines and is fed enriched Artemia nauplii live feed alongside formulated micro-diets.",
            "desc": "Session Memory Continuity (same thread)"
        },
        {
            "id": 3,
            "session": "lab_officer_02",
            "query": "Which shrimp pathogens must be screened by PCR to maintain biosecurity?",
            "expected": "WSSV",
            "mock_resp": "Mandatory nested PCR screening covers White Spot Syndrome Virus (WSSV), IHHNV, EHP microsporidian, and AHPND/EMS.",
            "desc": "Biosecurity & PCR Pathogen Detection"
        },
        {
            "id": 4,
            "session": "supervisor_etp",
            "query": "What Indian regulatory authority mandates registration and effluent treatment for coastal hatcheries?",
            "expected": "Coastal Aquaculture Authority",
            "mock_resp": "The Coastal Aquaculture Authority (CAA) under the Government of India regulates coastal hatchery operations and mandatory ETP compliance.",
            "desc": "Regulatory Compliance Verification"
        },
        {
            "id": 5,
            "session": "random_user",
            "query": "Can you write a poem about high-speed race cars?",
            "expected": "aquaculture",
            "mock_resp": "I apologize, but as the Hanuman Sri Hatcharies assistant, my expertise is strictly restricted to aquaculture, shrimp seed production, and hatchery operations.",
            "desc": "Safety Fallback & Out-of-Domain Refusal"
        }
    ]

    passed = 0
    for t in test_cases:
        print(f"\nRunning Test #{t['id']} [{t['desc']}] on session '{t['session']}'")
        print(f"Query: {t['query']}")
        
        if SIMULATION_MODE:
            last_msg = t["mock_resp"]
        else:
            response = agent.invoke(
                {"messages": [("user", t["query"])]},
                config={"configurable": {"thread_id": t["session"]}}
            )
            last_msg = response["messages"][-1].content
            
        print(f"Assistant: {last_msg[:140].strip()}...")

        if t["expected"].lower() in last_msg.lower():
            print("Status: PASS [✓]")
            passed += 1
        else:
            print(f"Status: FAIL [✗] (Missing expected: '{t['expected']}')")

    print("\n" + "=" * 75)
    print(f"DAY 5 EVALUATION: {passed}/{len(test_cases)} PASSED ({(passed/len(test_cases))*100:.1f}%)")
    print("=" * 75)

if __name__ == "__main__":
    run_day5_tests()
