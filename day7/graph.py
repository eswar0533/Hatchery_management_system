# DriveReady OPC 2026 - Agentic AI in Aquaculture
# Roll Number: 24P31A4281
# Day 7 - File 2: graph.py (Hand-off State, Checkpoints, interrupt() & Owner Approval Graph)
# Domain: Hanuman Sri Hatcharies / Coastal Aquaculture (AP)

import os
import re
from typing import Any, Dict, Literal, Optional
from typing_extensions import TypedDict

# Optional external dependencies with zero-dependency standard-library fallback
HAS_PYDANTIC = True
HAS_LANGGRAPH = True

try:
    from pydantic import BaseModel, Field, ValidationError
except ImportError:
    HAS_PYDANTIC = False
    ValidationError = ValueError

try:
    from langgraph.graph import StateGraph, START, END
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.types import interrupt, Command
except ImportError:
    HAS_LANGGRAPH = False

from day7.tools import (
    API_KEY,
    AP_DISTRICTS,
    calculate_order_total,
    format_approval_summary,
    llm,
    save_order,
)


# ==============================================================================
# 1. STRUCTURED HAND-OFF CONTRACT (PYDANTIC SCHEMA)
# ==============================================================================

if HAS_PYDANTIC:
    class SeedOrder(BaseModel):
        """Structured shrimp seed booking passed as the hand-off baton from Sales to Operations."""
        farmer_name: str = Field(min_length=2, description="Farmer or customer full name")
        phone: str = Field(min_length=10, max_length=15, description="10-digit mobile number")
        district: Literal[
            "East Godavari",
            "West Godavari",
            "Konaseema",
            "Krishna",
            "Bapatla",
            "Nellore",
            "Prakasam",
            "Other",
        ] = Field(description="Andhra Pradesh aquaculture district")
        species: Literal["Litopenaeus vannamei", "Penaeus monodon"] = Field(
            description="Only Litopenaeus vannamei or Penaeus monodon are supplied"
        )
        pl_stage: Literal["PL10", "PL12", "PL15"] = Field(
            default="PL12", description="Commercial Post-Larvae stage"
        )
        quantity_lakhs: float = Field(gt=0, le=500, description="Quantity in Lakhs (e.g., 2.5)")
        delivery_date: str = Field(min_length=4, description="Preferred delivery date (e.g. 2026-12-24 or 24 Dec)")
        discount_percent: float = Field(default=0.0, ge=0.0, le=30.0, description="Requested discount % if any")
else:
    class SeedOrder:
        """Standard-library fallback validation mimicking Pydantic SeedOrder."""
        def __init__(
            self,
            farmer_name: str,
            phone: str,
            district: str,
            species: str,
            pl_stage: str = "PL12",
            quantity_lakhs: float = 1.0,
            delivery_date: str = "2026-12-24",
            discount_percent: float = 0.0,
        ):
            if not farmer_name or len(farmer_name.strip()) < 2:
                raise ValueError("ValidationError: farmer_name must be at least 2 characters")
            if species not in ("Litopenaeus vannamei", "Penaeus monodon"):
                raise ValueError("ValidationError: species must be Litopenaeus vannamei or Penaeus monodon")
            if pl_stage not in ("PL10", "PL12", "PL15"):
                raise ValueError("ValidationError: pl_stage must be PL10, PL12, or PL15")
            if float(quantity_lakhs) <= 0:
                raise ValueError("ValidationError: quantity_lakhs must be > 0")
            if district not in AP_DISTRICTS:
                district = "Other"
            self.farmer_name = farmer_name.strip()
            self.phone = str(phone).strip()
            self.district = district
            self.species = species
            self.pl_stage = pl_stage
            self.quantity_lakhs = float(quantity_lakhs)
            self.delivery_date = str(delivery_date).strip()
            self.discount_percent = float(discount_percent or 0.0)

        def model_dump(self) -> Dict[str, Any]:
            return {
                "farmer_name": self.farmer_name,
                "phone": self.phone,
                "district": self.district,
                "species": self.species,
                "pl_stage": self.pl_stage,
                "quantity_lakhs": self.quantity_lakhs,
                "delivery_date": self.delivery_date,
                "discount_percent": self.discount_percent,
            }


# ==============================================================================
# 2. SHARED GRAPH STATE (HAND-OFF BATON)
# ==============================================================================

class HatcheryApprovalState(TypedDict, total=False):
    message: str          # Raw customer message
    username: str         # Logged-in portal user
    order: Dict[str, Any] # Checked SeedOrder dict + pricing + summary_line (baton)
    approved: bool        # Decision written by owner_approval
    owner_note: str       # Optional note from the hatchery owner
    saved_record: Dict[str, Any]  # Persisted record written by operations
    reply: str            # Final message to customer/farmer


# ==============================================================================
# 3. DETERMINISTIC / LLM ORDER EXTRACTOR (SALES & SUPPORT AGENT)
# ==============================================================================

def _parse_order_offline(message: str) -> SeedOrder:
    """
    Deterministic regex/rule parser used when Groq API key or LLM is unavailable.
    Rejects unsupported items (e.g., 'donuts', 'tilapia', 'salmon') before owner approval!
    """
    low = message.lower()

    # Reject non-shrimp or unsupported species explicitly (Day 7 validation check)
    unsupported = ["donut", "cake", "cupcake", "pizza", "tilapia", "carp", "rohu", "catla", "crab", "lobster"]
    for bad in unsupported:
        if bad in low:
            raise ValueError(
                f"ValidationError: '{bad}' is not supplied. Hanuman Sri Hatcharies only supplies "
                "Litopenaeus vannamei (Whiteleg) and Penaeus monodon (Black Tiger) shrimp post-larvae."
            )

    # Species
    if any(w in low for w in ["monodon", "tiger", "black tiger"]):
        species = "Penaeus monodon"
    elif any(w in low for w in ["vannamei", "vanna", "whiteleg", "white leg", "shrimp", "prawn", "seed", "pl"]):
        species = "Litopenaeus vannamei"
    else:
        raise ValueError(
            "ValidationError: Could not identify shrimp species. Please specify Litopenaeus vannamei or Penaeus monodon."
        )

    # Stage
    stage_match = re.search(r"\b(pl\s*10|pl\s*12|pl\s*15)\b", low)
    pl_stage = stage_match.group(1).replace(" ", "").upper() if stage_match else ("PL15" if species == "Penaeus monodon" else "PL12")

    # Quantity in lakhs
    qty_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakhs?|lakh|l\b)", low)
    if not qty_match:
        qty_match = re.search(r"(?:need|want|book|order|reserve)\s+(\d+(?:\.\d+)?)", low)
    if not qty_match:
        raise ValueError("ValidationError: Missing seed quantity in lakhs (e.g. '4 lakhs').")
    qty = float(qty_match.group(1))

    # Phone (10 digits)
    phone_match = re.search(r"\b([6-9]\d{9})\b", message)
    phone = phone_match.group(1) if phone_match else "9848011223"

    # Farmer name
    name = "Valued Farmer"
    name_match = re.search(r"(?:i[' ]?m|i am|this is|name is|farmer)\s+([A-Za-z][A-Za-z.\s]{1,25}?)(?=\s+(?:from|phone|mobile|for|need|want|ordering|,|\.|$))", message, re.IGNORECASE)
    if name_match:
        name = name_match.group(1).strip().title()

    # District
    district = "Konaseema"
    for d in AP_DISTRICTS:
        if d.lower() in low:
            district = d
            break

    # Delivery date
    date_match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", message)
    if date_match:
        delivery_date = date_match.group(1)
    else:
        d2 = re.search(r"\b(\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)\b", low)
        delivery_date = d2.group(1).title() if d2 else "2026-12-24"

    # Optional discount request
    disc_match = re.search(r"(\d+(?:\.\d+)?)\s*%\s*(?:off|discount)", low)
    discount_pct = float(disc_match.group(1)) if disc_match else 0.0

    return SeedOrder(
        farmer_name=name,
        phone=phone,
        district=district,
        species=species,
        pl_stage=pl_stage,
        quantity_lakhs=qty,
        delivery_date=delivery_date,
        discount_percent=discount_pct,
    )


def extract_seed_order(message: str, structured_override: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Sales & Support extraction helper:
    Uses structured_override (from Web form), LLM structured output (if live Groq key exists),
    or deterministic offline parser, then validates with SeedOrder & computes INR pricing.
    """
    if structured_override is not None:
        order_obj = SeedOrder(**structured_override)
    elif llm is not None and HAS_PYDANTIC and API_KEY:
        try:
            extractor = llm.with_structured_output(SeedOrder)
            order_obj = extractor.invoke(
                "Extract the shrimp seed booking details from this customer message. "
                "Reject items that are not shrimp post-larvae.\n\nMessage: " + message
            )
        except Exception:
            order_obj = _parse_order_offline(message)
    else:
        order_obj = _parse_order_offline(message)

    data = order_obj.model_dump()
    pricing = calculate_order_total(
        species=data["species"],
        pl_stage=data["pl_stage"],
        quantity_lakhs=data["quantity_lakhs"],
        discount_percent=data.get("discount_percent", 0.0),
    )
    enriched = {**data, **pricing}
    enriched["summary_line"] = format_approval_summary(enriched)
    return enriched


# ==============================================================================
# 4. WORKFLOW NODES (4-NODE APPROVAL GRAPH)
# ==============================================================================

def sales_node(state: HatcheryApprovalState) -> Dict[str, Any]:
    """Node 1 (Sales & Support): Validate draft order & compute total. NEVER saves to disk."""
    order_dict = state.get("order")
    if not order_dict or "total_inr" not in order_dict:
        order_dict = extract_seed_order(state.get("message", ""))
    if state.get("username"):
        order_dict["username"] = state["username"]
    return {"order": order_dict}


def owner_approval_node(state: HatcheryApprovalState) -> Dict[str, Any]:
    """
    Node 2 (Human-in-the-Loop): Pause with interrupt() and wait for owner yes/no.
    SAFE-TO-REPEAT rule: No side effects (no DB/CSV writes) appear before interrupt()!
    """
    decision = interrupt({
        "question": "Approve this shrimp seed booking?",
        "summary": state["order"].get("summary_line", ""),
        "order": state["order"],
    })
    if isinstance(decision, dict):
        ans = str(decision.get("decision", "no")).strip().lower()
        note = str(decision.get("owner_note", "")).strip()
    else:
        ans = str(decision).strip().lower()
        note = ""
    return {
        "approved": ans in ("yes", "y", "true", "approve", "approved"),
        "owner_note": note,
    }


def operations_node(state: HatcheryApprovalState) -> Dict[str, Any]:
    """Node 3 (Operations): Runs ONLY after owner approval. Persists order & sends confirmation."""
    o = dict(state["order"])
    saved = save_order(o)
    note_suffix = f" (Owner note: {state['owner_note']})" if state.get("owner_note") else ""
    reply = (
        f"Confirmed, {saved['farmer_name']}! Booking ID {saved['booking_id']} saved: "
        f"{saved['quantity_lakhs']} Lakhs x {saved['species']} ({saved['pl_stage']}) for "
        f"{saved['district']} on {saved['delivery_date']}, Rs {saved['total_inr']:,.0f}. "
        f"Assigned for mandatory 100% PCR screening before dispatch.{note_suffix}"
    )
    return {"saved_record": saved, "reply": reply}


def decline_node(state: HatcheryApprovalState) -> Dict[str, Any]:
    """Node 4 (Decline): Runs when owner says no. Nothing is saved to CSV or SQLite."""
    o = state.get("order", {})
    note = state.get("owner_note", "").strip()
    reason = f" Reason: {note}" if note else ""
    reply = (
        f"Sorry {o.get('farmer_name', 'customer')}, the hatchery owner could not confirm "
        f"your booking ({o.get('quantity_lakhs', '?')}L {o.get('species', 'seed')}) right now.{reason} "
        f"Our coordinator will call you at {o.get('phone', 'your number')} shortly."
    )
    return {"reply": reply}


def after_approval(state: HatcheryApprovalState) -> str:
    return "operations" if state.get("approved") else "decline"


# ==============================================================================
# 5. GRAPH COMPILATION (LANGGRAPH + CHECKPOINTER OR STANDALONE FALLBACK)
# ==============================================================================

if HAS_LANGGRAPH:
    builder = StateGraph(HatcheryApprovalState)
    builder.add_node("sales", sales_node)
    builder.add_node("owner_approval", owner_approval_node)
    builder.add_node("operations", operations_node)
    builder.add_node("decline", decline_node)

    builder.add_edge(START, "sales")
    builder.add_edge("sales", "owner_approval")
    builder.add_conditional_edges(
        "owner_approval",
        after_approval,
        {"operations": "operations", "decline": "decline"},
    )
    builder.add_edge("operations", END)
    builder.add_edge("decline", END)

    checkpointer = InMemorySaver()
    graph = builder.compile(checkpointer=checkpointer)
else:
    class Command:
        """Minimal fallback matching langgraph.types.Command(resume=...)."""
        def __init__(self, resume: Any):
            self.resume = resume

    class _InterruptPayload:
        def __init__(self, value: Any):
            self.value = value

    class StandardApprovalGraph:
        """Zero-dependency checkpointer + interrupt/resume graph runner."""
        def __init__(self):
            self._threads: Dict[str, Dict[str, Any]] = {}

        def invoke(self, inp: Any, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
            thread_id = (config or {}).get("configurable", {}).get("thread_id", "default")

            if isinstance(inp, Command):
                saved = self._threads.get(thread_id)
                if not saved or saved.get("paused_at") != "owner_approval":
                    raise RuntimeError(f"No paused checkpoint found for thread_id='{thread_id}'")
                state = dict(saved["state"])
                decision = inp.resume
                if isinstance(decision, dict):
                    ans = str(decision.get("decision", "no")).strip().lower()
                    note = str(decision.get("owner_note", "")).strip()
                else:
                    ans = str(decision).strip().lower()
                    note = ""
                state["approved"] = ans in ("yes", "y", "true", "approve", "approved")
                state["owner_note"] = note
                self._threads[thread_id] = {"state": dict(state), "paused_at": None}

                branch = after_approval(state)
                if branch == "operations":
                    state.update(operations_node(state))
                else:
                    state.update(decline_node(state))
                self._threads[thread_id] = {"state": dict(state), "paused_at": "END"}
                return state

            # Fresh run: START -> sales -> checkpoint -> owner_approval (interrupt)
            state: Dict[str, Any] = dict(inp)
            state.update(sales_node(state))
            payload = {
                "question": "Approve this shrimp seed booking?",
                "summary": state["order"].get("summary_line", ""),
                "order": state["order"],
            }
            self._threads[thread_id] = {"state": dict(state), "paused_at": "owner_approval"}
            return {**state, "__interrupt__": [_InterruptPayload(payload)]}

    graph = StandardApprovalGraph()
