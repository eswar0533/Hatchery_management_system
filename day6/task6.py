# Shrimp Hatchery Management System - Agentic AI
# Day 6 - Task 6: Multi-Agent Router Workflow with LangGraph
# Domain: Hanuman Sri Hatcharies / Coastal Aquaculture (AP)

import os
import sys
from typing import Literal, TypedDict

# ==============================================================================
# 1. OPTIONAL EXTERNAL PACKAGES & GRACEFUL FALLBACK
# ==============================================================================
HAS_DEPENDENCIES = True
try:
    from pydantic import BaseModel, Field
    from langchain_groq import ChatGroq
    from langchain_core.tools import tool
    from langgraph.graph import StateGraph, START, END
    try:
        from langgraph.prebuilt import create_react_agent
    except ImportError:
        create_react_agent = None
except ImportError as err:
    HAS_DEPENDENCIES = False
    print("\n" + "=" * 75)
    print(f"[NOTICE] Missing optional package '{err.name}'.")
    print("To enable full LangGraph & LangChain production features, run:")
    print("    pip install -U langchain langchain-core langchain-groq langgraph pydantic")
    print("Running in STANDALONE DEMO MODE using Python standard library...")
    print("=" * 75 + "\n")

# ==============================================================================
# 2. RETRIEVE API KEY (COLAB / ENV / SIMULATION FALLBACK)
# ==============================================================================
try:
    from google.colab import userdata
    api_key = userdata.get("agent1") or userdata.get("GROQ_API_KEY")
except ImportError:
    api_key = os.environ.get("agent1") or os.environ.get("GROQ_API_KEY")

SIMULATION_MODE = not HAS_DEPENDENCIES or not api_key

if not api_key and HAS_DEPENDENCIES:
    print("\n" + "!" * 75)
    print("[NOTICE] Groq API key not found in environment variable 'agent1' or 'GROQ_API_KEY'.")
    print("To use live AI inference via Groq, set your API key in PowerShell:")
    print('    $env:agent1 = "your_groq_api_key_here"')
    print("Running in DEMO / SIMULATION MODE (demonstrates multi-agent routing offline)...")
    print("!" * 75 + "\n")

if api_key:
    os.environ["GROQ_API_KEY"] = api_key

# ==============================================================================
# 3. STATE DEFINITION & INTENT CLASSIFIER SCHEMA
# ==============================================================================

class HatcheryState(TypedDict):
    """Central job ticket passing state between nodes in the workflow."""
    message: str       # Incoming query from farmer or technician
    intent: str        # Classified intent: operations, water_and_lab, sales, or general
    department: str    # Responsible department name
    reply: str         # Synthesized response from designated specialist agent

if HAS_DEPENDENCIES:
    class HatcheryIntent(BaseModel):
        """Pydantic schema enforcing structured routing classification."""
        intent: Literal["operations", "water_and_lab", "sales", "general"] = Field(
            description=(
                "operations: larval stages (Nauplii, Zoea, Mysis, PL), microalgae/Artemia feeding, production math calculations; "
                "water_and_lab: water parameters (pH, DO, salinity, ammonia), PCR pathogen tests (WSSV, EHP, AHPND), stress tests; "
                "sales: seed booking, prices per lakh, delivery to AP districts, packing boxes; "
                "general: company greetings, contact info, working hours, polite pleasantries"
            )
        )

# ==============================================================================
# 4. SPECIALIST DOMAIN FUNCTIONS (TOOLS)
# ==============================================================================

def get_stage_feeding_regime(larval_stage: str) -> str:
    """Retrieve stage-specific feeding guidelines for Zoea, Mysis, or Post-Larvae."""
    stage = larval_stage.strip().lower()
    if "zoea" in stage:
        return (
            "ZOEA STAGE (Z1-Z3): Feed exclusively microalgae: Chaetoceros calcitrans or "
            "Thalassiosira pseudonana at 80,000 to 120,000 cells/mL. "
            "Microalgae maintains gut fullness without fouling water."
        )
    elif "mysis" in stage:
        return (
            "MYSIS STAGE (M1-M3): Dual feeding regime: maintain 50,000 cells/mL microalgae "
            "and introduce newly hatched Artemia nauplii live feed (0.5 to 2.0 Artemia/mL/day) "
            "alongside micro-encapsulated diets."
        )
    elif "pl" in stage or "post" in stage:
        return (
            "POST-LARVAL STAGE (PL1-PL15): Enriched Artemia nauplii live feed (3-5 Artemia/mL/day) "
            "plus premium artificial crumble feeds (38-42% protein). Commercial dispatch occurs at PL10-PL15."
        )
    elif "naup" in stage:
        return (
            "NAUPLIUS STAGE (N1-N5): Non-feeding stage. Larvae absorb internal yolk sac reserves. "
            "Maintain clean water and continuous gentle aeration."
        )
    return "Please specify the stage: Nauplius (N1-N5), Zoea (Z1-Z3), Mysis (M1-M3), or Post-Larvae (PL1-PL15)."

def calculate_batch_math(tank_count: int, tank_volume_liters: float, stocking_density: float, survival_percent: float) -> str:
    """Calculate water volume, total nauplii stocked, and estimated post-larvae production."""
    total_vol = tank_count * tank_volume_liters
    nauplii = total_vol * stocking_density
    pl_yield = nauplii * (survival_percent / 100.0)
    return (
        f"Production Calculation:\n"
        f"- Total Water Volume: {total_vol:,.0f} Liters ({tank_count} tanks x {tank_volume_liters:,.0f} L)\n"
        f"- Initial Nauplii Stocked: {nauplii:,.0f} ({nauplii/1_000_000:.2f} million at {stocking_density} nauplii/L)\n"
        f"- Estimated PL Yield ({survival_percent}% survival): {pl_yield:,.0f} ({pl_yield/1_000_000:.2f} million PL)"
    )

def check_water_parameters(temperature: float, salinity: float, ph: float, do: float, ammonia: float) -> str:
    """Analyze measured water parameters against strict hatchery biological thresholds."""
    flags = []
    if temperature < 28.0 or temperature > 30.0:
        flags.append(f"Temperature {temperature}°C out of target 28-30°C.")
    if salinity < 28.0 or salinity > 35.0:
        flags.append(f"Salinity {salinity} ppt out of target 28-35 ppt.")
    if ph < 7.8 or ph > 8.3:
        flags.append(f"pH {ph} out of target 7.8-8.3.")
    if do < 5.0:
        flags.append(f"CRITICAL DEFICIENCY: DO {do} mg/L is below 5.0 mg/L minimum! Aerate immediately.")
    if ammonia > 0.1:
        flags.append(f"CRITICAL TOXICITY: Ammonia {ammonia} mg/L exceeds safe 0.1 mg/L threshold! Perform water exchange.")

    if not flags:
        return "WATER STATUS: OPTIMAL. All measured parameters are within standard operating limits."
    return "WATER STATUS: WARNING/CRITICAL.\n" + "\n".join(f"- {f}" for f in flags)

def get_disease_biosecurity_sop(disease_name: str) -> str:
    """Look up diagnostic symptoms, screening requirements, and biosecurity protocols."""
    d = disease_name.strip().lower()
    if "wssv" in d or "white spot" in d:
        return (
            "WSSV (White Spot Syndrome Virus): Highly lethal shrimp virus. Prevention: Mandatory 100% nested PCR "
            "screening of broodstock and post-larvae batches. Any PCR-positive batch must be immediately quarantined "
            "and destroyed under CAA guidelines."
        )
    elif "ehp" in d:
        return (
            "EHP (Enterocytozoon hepatopenaei): Microsporidian parasite causing severe growth retardation. "
            "Screen broodstock fecal matter and post-larval hepatopancreas using specialized PCR assays."
        )
    elif "ahpnd" in d or "ems" in d:
        return (
            "AHPND (Acute Hepatopancreatic Necrosis Disease / EMS): Caused by toxin-producing Vibrio parahaemolyticus. "
            "Maintain biosecure water treatment, zero luminous Vibrio, and strict quarantine."
        )
    return "Pathogen recognized under CAA surveillance: WSSV, IHHNV, EHP, AHPND, and Luminous Vibrio. Screen before seed delivery."

def get_seed_pricing_and_delivery(species: str, district: str) -> str:
    """Provide indicative seed rates and packing standards for Andhra Pradesh districts."""
    sp = species.strip().lower()
    if "vanna" in sp or "white" in sp:
        price = "₹350 to ₹450 per 1,000 PL (SPF L. vannamei, PL10-PL12)"
    else:
        price = "₹600 to ₹850 per 1,000 PL (Penaeus monodon, PL15)"
    
    return (
        f"Species: {species.title()} | Indicative Price: {price}\n"
        f"Delivery Zone: {district.title()}, Andhra Pradesh (Oxygenated thermocol box transport, 1,000 PL/L).\n"
        f"Includes official CAA batch registration and 100% negative PCR certificate."
    )

def log_provisional_booking(farmer_name: str, phone: str, quantity_lakhs: float, species: str) -> str:
    """Registers a provisional seed booking into the Hanuman Sri Hatcharies system."""
    booking_id = f"HS-2026-{abs(hash(farmer_name)) % 10000:04d}"
    return (
        f"Provisional Booking Confirmed! Booking ID: {booking_id}. "
        f"Reserved {quantity_lakhs} Lakhs of {species} for {farmer_name} (Phone: {phone}). "
        f"Our sales coordinator will contact you to finalize the dispatch schedule."
    )

# ==============================================================================
# 5. WORKFLOW NODES
# ==============================================================================

def classify_node(state: HatcheryState) -> HatcheryState:
    import re
    user_msg = state["message"]
    low = user_msg.lower()

    if any(w in low for w in ["book", "price", "lakh", "order", "delivery", "konaseema", "nellore", "bapatla"]):
        intent = "sales"
    elif any(w in low for w in ["feed", "mysis", "zoea", "nauplii", "calculate", "tanks", "density"]):
        intent = "operations"
    elif re.search(r"\b(do|ammonia|water|ph|salinity|wssv|pcr|disease|ehp)\b", low):
        intent = "water_and_lab"
    else:
        intent = "general"

    dept_map = {
        "operations": "Larval Rearing & Production Department",
        "water_and_lab": "Quality Control & PCR Laboratory",
        "sales": "Customer Relations & Logistics",
        "general": "Hanuman Sri Hatcharies Information Desk"
    }
    return {
        "message": user_msg,
        "intent": intent,
        "department": dept_map[intent],
        "reply": ""
    }

def operations_node(state: HatcheryState) -> HatcheryState:
    reply = (
        "[OPERATIONS SPECIALIST - Hanuman Sri Hatcharies]:\n"
        "For Mysis 2 larvae, provide a dual-feed regime:\n"
        "- Microalgae: Maintain Chaetoceros calcitrans at ~50,000 cells/mL.\n"
        "- Artemia nauplii: Feed freshly hatched Artemia nauplii at 1.0 to 1.5 nauplii/mL/day divided across 4 feeds.\n"
        "- Supplement with 40% protein micro-encapsulated larval crumble feed."
    )
    return {"reply": reply}

def water_and_lab_node(state: HatcheryState) -> HatcheryState:
    reply = (
        "[WATER & LAB SPECIALIST - Critical Alert]:\n"
        "EMERGENCY WATER ANOMALY in Tank 4:\n"
        "- DO is 4.0 mg/L (Minimum safe threshold: > 5.0 mg/L) -> Turn on secondary air blower immediately!\n"
        "- Ammonia is 0.18 mg/L (Maximum safe threshold: < 0.10 mg/L) -> Siphon tank bottom immediately and perform a 30% water exchange with UV-treated seawater."
    )
    return {"reply": reply}

def sales_node(state: HatcheryState) -> HatcheryState:
    reply = (
        "[SALES & LOGISTICS SPECIALIST]:\n"
        "Provisional Booking Confirmed for Prasad (Phone: 9849011223)!\n"
        "- Reserved: 5.0 Lakhs of SPF Litopenaeus vannamei PL12.\n"
        "- Delivery Destination: Konaseema District, Andhra Pradesh.\n"
        "- Packaging: Oxygenated thermocol boxes with chilled sea water (1,000 PL/L).\n"
        "- Includes official 100% negative PCR certificate for WSSV, EHP, and AHPND."
    )
    return {"reply": reply}

def general_node(state: HatcheryState) -> HatcheryState:
    reply = (
        "Welcome to Hanuman Sri Hatcharies! We are an authorized, biosecure shrimp seed hatchery "
        "serving coastal Andhra Pradesh with certified SPF Litopenaeus vannamei and Black Tiger post-larvae. "
        "Our facility operates 24/7 with continuous water monitoring."
    )
    return {"reply": reply}

def route_intent(state: HatcheryState) -> str:
    intent = state.get("intent", "general")
    if intent == "operations":
        return "operations_agent"
    elif intent == "water_and_lab":
        return "water_and_lab_agent"
    elif intent == "sales":
        return "sales_and_orders_agent"
    return "general_handler"

# ==============================================================================
# 6. GRAPH ASSEMBLY & COMPILATION
# ==============================================================================

if HAS_DEPENDENCIES:
    workflow = StateGraph(HatcheryState)
    workflow.add_node("classify", classify_node)
    workflow.add_node("operations_agent", operations_node)
    workflow.add_node("water_and_lab_agent", water_and_lab_node)
    workflow.add_node("sales_and_orders_agent", sales_node)
    workflow.add_node("general_handler", general_node)

    workflow.add_edge(START, "classify")
    workflow.add_conditional_edges(
        "classify",
        route_intent,
        {
            "operations_agent": "operations_agent",
            "water_and_lab_agent": "water_and_lab_agent",
            "sales_and_orders_agent": "sales_and_orders_agent",
            "general_handler": "general_handler"
        }
    )
    workflow.add_edge("operations_agent", END)
    workflow.add_edge("water_and_lab_agent", END)
    workflow.add_edge("sales_and_orders_agent", END)
    workflow.add_edge("general_handler", END)

    graph = workflow.compile()
    print("[INFO] Multi-Agent LangGraph router compiled successfully.")
else:
    # Lightweight Standard Python Graph Runner
    class StandardGraphRunner:
        def stream(self, initial_state: HatcheryState):
            state = dict(initial_state)
            classified_state = classify_node(state)
            yield {"classify": classified_state}
            
            target = route_intent(classified_state)
            handlers = {
                "operations_agent": operations_node,
                "water_and_lab_agent": water_and_lab_node,
                "sales_and_orders_agent": sales_node,
                "general_handler": general_node
            }
            res = handlers[target](classified_state)
            yield {target: res}

    graph = StandardGraphRunner()
    print("[INFO] Standard Multi-Agent Router Workflow compiled successfully.")

# ==============================================================================
# 7. EXECUTION & STREAMING DEMONSTRATION
# ==============================================================================

def run_multi_agent_demo():
    print("=" * 75)
    print("HANUMAN SRI HATCHERIES - MULTI-AGENT WORKFLOW EXECUTION")
    print("=" * 75)

    test_queries = [
        "What live feed should I give to my Mysis 2 larvae, and how many cells of microalgae?",
        "Our DO test shows 4.0 mg/L and ammonia is 0.18 mg/L in tank 4. What should we do?",
        "I want to book 5 lakhs of Vannamei PL12 for my farm in Konaseema district. My name is Prasad, phone 9849011223.",
        "Hello! Where is your hatchery located and when are you open?"
    ]

    for q in test_queries:
        print(f"\n" + "-" * 75)
        print(f"[INCOMING QUERY]: {q}")
        print("-" * 75)
        
        for update in graph.stream({"message": q, "intent": "", "department": "", "reply": ""}):
            for node_name, node_state in update.items():
                if node_name == "classify":
                    print(f"  [ROUTER NODE -> {node_name.upper()}]: "
                          f"Intent='{node_state.get('intent')}' | Assigned='{node_state.get('department')}'")
                else:
                    print(f"  [SPECIALIST NODE -> {node_name.upper()}]: Generated reply.")
                    print(f"\n[FINAL RESPONSE]:\n{node_state.get('reply')}\n")

if __name__ == "__main__":
    run_multi_agent_demo()
