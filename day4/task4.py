# DriveReady OPC 2026 - Agentic AI in Aquaculture
# Roll Number: 24P31A4281
# Day 4 - Task 4: Tools, Structured Output & Record Persistence
# Domain: Hanuman Sri Hatcharies / Coastal Aquaculture (AP)

import os
import sys
import json
from datetime import datetime
from typing import Literal, Optional

# 1. Dependency check with fallback
HAS_PYDANTIC = True
HAS_LANGCHAIN = True
try:
    from pydantic import BaseModel, Field
except ImportError:
    HAS_PYDANTIC = False

try:
    from langchain_groq import ChatGroq
    from langchain_core.tools import tool
except ImportError:
    HAS_LANGCHAIN = False

if not HAS_PYDANTIC or not HAS_LANGCHAIN:
    print("\n" + "=" * 70)
    print("[NOTICE] External packages 'pydantic' or 'langchain-groq' not detected.")
    print("To enable cloud tool calling & live structured extraction, run:")
    print("    pip install pydantic langchain langchain-core langchain-groq")
    print("Running in STANDALONE DEMO MODE using Python standard library...")
    print("=" * 70 + "\n")

# 2. Retrieve API key
try:
    from google.colab import userdata
    api_key = userdata.get("agent1") or userdata.get("GROQ_API_KEY")
except ImportError:
    api_key = os.environ.get("agent1") or os.environ.get("GROQ_API_KEY")

SIMULATION_MODE = not HAS_PYDANTIC or not HAS_LANGCHAIN or not api_key

if not api_key and HAS_PYDANTIC and HAS_LANGCHAIN:
    print("\n" + "!" * 70)
    print("[NOTICE] API key not found in environment variable 'agent1' or 'GROQ_API_KEY'.")
    print("To use live AI inference on Groq, set your API key in PowerShell:")
    print('    $env:agent1 = "your_groq_api_key_here"')
    print("Running in DEMO / SIMULATION MODE for offline demonstration...")
    print("!" * 70 + "\n")

if api_key:
    os.environ["GROQ_API_KEY"] = api_key

MODEL = "openai/gpt-oss-20b"

# ==============================================================================
# 1. PERSISTENCE SETUP
# ==============================================================================

RECORDS_FILE = os.path.join(os.path.dirname(__file__), "hatchery_records.json")
ws = None

try:
    from google.colab import auth
    import gspread
    from google.auth import default

    auth.authenticate_user()
    creds, _ = default()
    gc = gspread.authorize(creds)

    try:
        sh = gc.open("Hanuman Sri Hatcharies - Bookings")
    except gspread.SpreadsheetNotFound:
        sh = gc.create("Hanuman Sri Hatcharies - Bookings")

    ws = sh.sheet1
    if not ws.row_values(1):
        ws.append_row([
            "farmer_name",
            "phone",
            "district",
            "species",
            "pl_stage",
            "quantity_lakhs",
            "delivery_date",
            "timestamp"
        ])
    print("[INFO] Google Sheets connected:", sh.url)
except Exception:
    print("[INFO] Using local file persistence (hatchery_records.json).")

def persist_booking(record: dict):
    """Appends record to Google Sheets if connected, and persists to local JSON file."""
    if ws is not None:
        try:
            ws.append_row([
                record["farmer_name"],
                record["phone"],
                record["district"],
                record["species"],
                record["pl_stage"],
                record["quantity_lakhs"],
                record["delivery_date"],
                datetime.now().isoformat()
            ])
            print("[PERSISTENCE] Record logged to Google Sheet.")
        except Exception as e:
            print(f"[WARNING] Failed to write to Google Sheets: {e}")

    existing_records = []
    if os.path.exists(RECORDS_FILE):
        try:
            with open(RECORDS_FILE, "r", encoding="utf-8") as f:
                existing_records = json.load(f)
        except Exception:
            existing_records = []

    existing_records.append(record)
    with open(RECORDS_FILE, "w", encoding="utf-8") as f:
        json.dump(existing_records, f, indent=2)
    print(f"[PERSISTENCE] Saved to local database: {RECORDS_FILE}")

# ==============================================================================
# 2. SCHEMAS FOR STRUCTURED EXTRACTION
# ==============================================================================

if HAS_PYDANTIC:
    class SeedEnquiry(BaseModel):
        farmer_name: str = Field(description="Full name of the aquaculture farmer")
        phone: str = Field(description="10-digit mobile contact number")
        district: Literal[
            "East Godavari", "West Godavari", "Konaseema",
            "Krishna", "Bapatla", "Nellore", "Prakasam", "Other"
        ] = Field(description="District of the shrimp farm in Andhra Pradesh")
        species: Literal["Litopenaeus vannamei", "Penaeus monodon"] = Field(
            description="Cultured shrimp species requested"
        )
        pl_stage: Literal["PL10", "PL12", "PL15"] = Field(
            description="Desired commercial post-larvae seed stage"
        )
        quantity_lakhs: float = Field(
            description="Quantity of post-larvae in lakhs (e.g., 2.5 means 250,000 seeds)"
        )
        delivery_date: str = Field(description="Preferred delivery date in YYYY-MM-DD format")
else:
    class SeedEnquiry:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)
        def model_dump_json(self, indent=2):
            return json.dumps(self.__dict__, indent=indent)

# ==============================================================================
# 3. DOMAIN TOOLS / FUNCTIONS
# ==============================================================================

def get_species_profile(species_name: str) -> str:
    """Retrieve official biological characteristics and seed norms for a shrimp species."""
    species = species_name.strip().lower()
    if "vanna" in species or "white" in species:
        return (
            "Species: Litopenaeus vannamei (Whiteleg Shrimp)\n"
            "Optimal Salinity: 28-35 ppt (Hatchery) | Commercial Stage: PL10-PL12\n"
            "Growth Rate: Fast (0.2-0.3 g/day) | Stocking Density Tolerance: High (40-80/m2 in farm)\n"
            "Indicative Seed Rate: ₹350–₹450 per 1,000 PL (SPF certified)."
        )
    elif "mono" in species or "tiger" in species:
        return (
            "Species: Penaeus monodon (Black Tiger Shrimp)\n"
            "Optimal Salinity: 30-35 ppt (Hatchery) | Commercial Stage: PL15\n"
            "Growth Rate: Premium large size | Farm Stocking Density: 15-30/m2\n"
            "Indicative Seed Rate: ₹600–₹850 per 1,000 PL."
        )
    return "Species not recognized. We supply Litopenaeus vannamei and Penaeus monodon."

def calculate_batch_production(
    tank_count: int,
    tank_volume_liters: float,
    stocking_density_per_liter: float,
    survival_rate_percent: float
) -> str:
    """Calculate water volume, initial nauplii stocked, and estimated post-larvae production."""
    total_volume = tank_count * tank_volume_liters
    initial_nauplii = total_volume * stocking_density_per_liter
    pl_output = initial_nauplii * (survival_rate_percent / 100.0)
    
    result = {
        "tank_count": tank_count,
        "total_water_volume_liters": total_volume,
        "initial_nauplii_stocked": f"{initial_nauplii:,.0f} ({initial_nauplii / 1_000_000:.2f} million)",
        "assumed_survival_rate": f"{survival_rate_percent}%",
        "estimated_pl_production": f"{pl_output:,.0f} ({pl_output / 1_000_000:.2f} million PL)"
    }
    return json.dumps(result, indent=2)

def evaluate_water_parameters(
    temperature: float,
    salinity: float,
    ph: float,
    dissolved_oxygen: float,
    ammonia: float
) -> str:
    """Evaluate larval rearing water quality against biological limits."""
    alerts = []
    if temperature < 28.0 or temperature > 30.0:
        alerts.append(f"Temperature {temperature}°C out of range (Target: 28-30°C). Adjust water heaters/chillers.")
    if salinity < 28.0 or salinity > 35.0:
        alerts.append(f"Salinity {salinity} ppt out of range (Target: 28-35 ppt).")
    if ph < 7.8 or ph > 8.3:
        alerts.append(f"pH {ph} out of range (Target: 7.8-8.3). Check alkalinity and aerate.")
    if dissolved_oxygen < 5.0:
        alerts.append(f"CRITICAL: Dissolved Oxygen {dissolved_oxygen} mg/L is below 5.0 mg/L! Increase blower aeration immediately.")
    if ammonia > 0.1:
        alerts.append(f"CRITICAL: Total Ammonia {ammonia} mg/L exceeds safety threshold (<0.1 mg/L)! Siphon bottom waste and perform water exchange.")

    if not alerts:
        return "WATER QUALITY STATUS: OPTIMAL. All parameters within safe biological thresholds for shrimp larvae."
    return "WATER QUALITY STATUS: ALERT.\n" + "\n".join(f"- {a}" for a in alerts)

def record_seed_booking(
    farmer_name: str,
    phone: str,
    district: str,
    species: str,
    pl_stage: str,
    quantity_lakhs: float,
    delivery_date: str
) -> str:
    """Logs a confirmed shrimp seed order into the hatchery database and registers."""
    record = {
        "booking_id": f"HS-{datetime.now().strftime('%y%m%d%H%M')}",
        "farmer_name": farmer_name,
        "phone": phone,
        "district": district,
        "species": species,
        "pl_stage": pl_stage,
        "quantity_lakhs": quantity_lakhs,
        "delivery_date": delivery_date,
        "status": "LOGGED_PENDING_PCR_CLEARANCE"
    }
    persist_booking(record)
    return (
        f"Order successfully logged under ID '{record['booking_id']}' for {farmer_name} "
        f"({quantity_lakhs} Lakhs {species} {pl_stage} to {district} on {delivery_date}). "
        f"Batch assigned for mandatory PCR pre-dispatch screening."
    )

# ==============================================================================
# 4. DEMO & STRUCTURED OUTPUT EXTRACTION
# ==============================================================================

def run_demo():
    print("=" * 75)
    print("DEMO 1: TOOL EXECUTION - WATER QUALITY EVALUATION & PRODUCTION MATH")
    print("=" * 75)
    
    # Test Water Quality Tool
    water_eval = evaluate_water_parameters(
        temperature=29.0,
        salinity=32.0,
        ph=8.1,
        dissolved_oxygen=4.1,
        ammonia=0.15
    )
    print("\n[Tool Result - Water Quality]:\n", water_eval)

    # Test Production Math Tool
    calc_eval = calculate_batch_production(
        tank_count=10,
        tank_volume_liters=20000.0,
        stocking_density_per_liter=100.0,
        survival_rate_percent=60.0
    )
    print("\n[Tool Result - Batch Calculation]:\n", calc_eval)

    print("\n" + "=" * 75)
    print("DEMO 2: STRUCTURED OUTPUT EXTRACTION WITH PYDANTIC")
    print("=" * 75)

    raw_farmer_msg = (
        "Namaste! This is Srinivas from Bapatla district. My mobile number is 9440123456. "
        "I need 4 lakhs of Vannamei seeds, preferably PL12 stage, for stocking on 2026-12-15."
    )
    print(f"\n[Raw Unstructured Message]:\n{raw_farmer_msg}")

    if SIMULATION_MODE or not HAS_LANGCHAIN:
        parsed_enquiry = SeedEnquiry(
            farmer_name="Srinivas",
            phone="9440123456",
            district="Bapatla",
            species="Litopenaeus vannamei",
            pl_stage="PL12",
            quantity_lakhs=4.0,
            delivery_date="2026-12-15"
        )
    else:
        llm = ChatGroq(model=MODEL, temperature=0.2, max_retries=3)
        structured_extractor = llm.with_structured_output(SeedEnquiry)
        parsed_enquiry = structured_extractor.invoke(raw_farmer_msg)

    print(f"\n[Extracted Pydantic Object]:\n{parsed_enquiry.model_dump_json(indent=2)}")
    
    booking_result = record_seed_booking(
        farmer_name=parsed_enquiry.farmer_name,
        phone=parsed_enquiry.phone,
        district=parsed_enquiry.district,
        species=parsed_enquiry.species,
        pl_stage=parsed_enquiry.pl_stage,
        quantity_lakhs=parsed_enquiry.quantity_lakhs,
        delivery_date=parsed_enquiry.delivery_date
    )
    print("\n[Booking Tool Output]:\n", booking_result)

if __name__ == "__main__":
    run_demo()
