# DriveReady OPC 2026 - Agentic AI in Aquaculture
# Roll Number: 24P31A4281
# Day 7 - File 1: tools.py (Environment, Pricing Catalog & Order Persistence)
# Domain: Hanuman Sri Hatcharies / Coastal Aquaculture (AP)

import csv
import json
import os
from datetime import datetime
from typing import Dict, Any, Optional

# Load environment variables from .env (VS Code local project convention)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Retrieve Groq API key from .env / environment or Colab fallback
try:
    from google.colab import userdata
    API_KEY = userdata.get("agent1") or userdata.get("GROQ_API_KEY")
except ImportError:
    API_KEY = os.environ.get("agent1") or os.environ.get("GROQ_API_KEY")

if API_KEY:
    os.environ["GROQ_API_KEY"] = API_KEY

MODEL = "openai/gpt-oss-20b"

# Optional ChatGroq LLM client
HAS_GROQ = False
llm = None
try:
    from langchain_groq import ChatGroq
    if API_KEY:
        llm = ChatGroq(model=MODEL, temperature=0.2, max_retries=3)
        HAS_GROQ = True
except ImportError:
    pass

# Hatchery Commercial Seed Pricing (INR per 1,000 Post-Larvae / per Lakh = 100,000 PL)
# 1 Lakh PL = 100 * 1,000 PL
SEED_RATE_PER_LAKH: Dict[str, Dict[str, int]] = {
    "Litopenaeus vannamei": {
        "PL10": 35000,   # Rs 350 per 1,000 PL
        "PL12": 40000,   # Rs 400 per 1,000 PL
        "PL15": 45000,   # Rs 450 per 1,000 PL
    },
    "Penaeus monodon": {
        "PL10": 60000,   # Rs 600 per 1,000 PL
        "PL12": 70000,   # Rs 700 per 1,000 PL
        "PL15": 75000,   # Rs 750 per 1,000 PL
    },
}

AP_DISTRICTS = (
    "East Godavari",
    "West Godavari",
    "Konaseema",
    "Krishna",
    "Bapatla",
    "Nellore",
    "Prakasam",
    "Other",
)

DEFAULT_ORDERS_CSV = os.path.join(os.path.dirname(__file__), "data", "orders.csv")
DEFAULT_ORDERS_JSON = os.path.join(os.path.dirname(__file__), "data", "orders.json")


def calculate_order_total(
    species: str,
    pl_stage: str,
    quantity_lakhs: float,
    discount_percent: float = 0.0,
) -> Dict[str, Any]:
    """Compute base subtotal, discount amount, and final INR total for a seed order."""
    species_rates = SEED_RATE_PER_LAKH.get(species, SEED_RATE_PER_LAKH["Litopenaeus vannamei"])
    rate_per_lakh = species_rates.get(pl_stage, 40000)
    subtotal = round(quantity_lakhs * rate_per_lakh, 2)
    clamped_discount = max(0.0, min(float(discount_percent or 0.0), 30.0))
    discount_inr = round(subtotal * (clamped_discount / 100.0), 2)
    total_inr = round(subtotal - discount_inr, 2)
    return {
        "rate_per_lakh_inr": rate_per_lakh,
        "subtotal_inr": subtotal,
        "discount_percent": clamped_discount,
        "discount_inr": discount_inr,
        "total_inr": total_inr,
    }


def format_approval_summary(order: Dict[str, Any]) -> str:
    """Create a concise one-line summary for busy owner approval (Day 7 Topic 6)."""
    disc = f" · {order['discount_percent']}% off" if order.get("discount_percent", 0) > 0 else ""
    return (
        f"{order['farmer_name']} ({order['phone']}) · {order['quantity_lakhs']}L "
        f"{order['species']} {order['pl_stage']} · {order['district']} · "
        f"{order['delivery_date']}{disc} · Rs {order['total_inr']:,.0f}"
    )


def save_order(order: Dict[str, Any], path: str = DEFAULT_ORDERS_CSV, sync_sqlite: bool = True) -> Dict[str, Any]:
    """
    Operations Node persistence: ONLY called AFTER owner_approval returns True.
    Appends the approved order to data/orders.csv, data/orders.json, and SQLite if available.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    record = dict(order)
    record.setdefault("booking_id", f"HS-D7-{datetime.now().strftime('%y%m%d%H%M%S')}")
    record.setdefault("pcr_status", "PENDING_PRE_DISPATCH_PCR")
    record.setdefault("status", "CONFIRMED")
    record.setdefault("approved_at", datetime.now().isoformat(timespec="seconds"))

    fieldnames = [
        "booking_id",
        "farmer_name",
        "phone",
        "district",
        "species",
        "pl_stage",
        "quantity_lakhs",
        "delivery_date",
        "discount_percent",
        "total_inr",
        "pcr_status",
        "status",
        "approved_at",
    ]
    is_new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        if is_new:
            writer.writeheader()
        writer.writerow(record)

    # Also mirror to JSON for easy inspection
    json_path = os.path.splitext(path)[0] + ".json"
    existing = []
    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as jf:
                existing = json.load(jf)
        except Exception:
            existing = []
    existing.append(record)
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(existing, jf, indent=2, ensure_ascii=False)

    # Optionally sync into root SQLite hatchery.db so Web UI & SQL Studio see it immediately
    if sync_sqlite:
        try:
            import sys
            root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if root_dir not in sys.path:
                sys.path.insert(0, root_dir)
            import database
            database.add_booking(
                farmer_name=record["farmer_name"],
                phone=record["phone"],
                district=record["district"],
                species=record["species"],
                pl_stage=record["pl_stage"],
                quantity_lakhs=float(record["quantity_lakhs"]),
                delivery_date=record["delivery_date"],
                username=record.get("username", "farmer"),
                booking_id=record["booking_id"],
                pcr_status=record["pcr_status"],
                status=record["status"],
                estimated_price_inr=float(record["total_inr"]),
            )
        except Exception:
            pass

    return record
