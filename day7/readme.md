# Day 7 · VS Code, Hand-offs & Owner Approval (Human-in-the-Loop)

**Project:** Shrimp Hatchery Management System (Hanuman Sri Hatcharies)  
**Module:** DriveReady OPC 2026 - Level 3 Multi-Agent Architecture  
**Rule Enforced:** *"No shrimp seed booking or discount is confirmed or saved until the hatchery owner says yes."*

---

## 1. Moving from Colab to a Real VS Code Project

Week 1 ran inside Colab cells. A real product that listens continuously (and persists orders safely) lives in a structured VS Code workspace:

```text
Hatchery_management_system/
├── .env                  # GROQ_API_KEY=... (secret, NEVER committed)
├── .gitignore            # Protects .env, .venv/, *.db, credentials.json
├── .venv/                # Isolated Python virtual environment
├── requirements.txt      # Reproducible package dependencies
├── database.py           # Persistent SQLite database + approval checkpoints
├── app.py                # Unified Web Prototype (RBAC, Chat, HITL Queue, Water, Math, SQL)
└── day7/
    ├── tools.py          # load_dotenv(), LLM client, seed pricing, save_order()
    ├── graph.py          # SeedOrder Pydantic schema, HatcheryApprovalState, 4-node graph
    ├── app.py            # Terminal runner with thread_id, __interrupt__, Command(resume=...)
    ├── task7.py          # Standard daily runner entry point
    ├── data/orders.csv   # Approved orders CSV ledger
    └── readme.md         # Day 7 guide & architecture
```

### VS Code Virtual Environment & Secrets Setup
```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell
# source .venv/bin/activate     # Mac / Linux

# 2. Install packages
pip install -r requirements.txt

# 3. Copy .env.example to .env and add your real GROQ_API_KEY
copy .env.example .env

# 4. Run Day 7 Approval CLI or Full Web Prototype
python day7/app.py
python app.py
```

---

## 2. Why Split Into Two Agents (+ Owner in Between)?

| Warning Sign | Hanuman Sri Hatcharies Application |
| :--- | :--- |
| **Too many tools** | Mixing larval feeding, water lab checks, pricing, and CSV/DB writes confuses one agent |
| **Clashing rules** | "Be warm and helpful to coastal AP farmers" vs "Be strict and exact with booking ledgers" |
| **Different permissions** | Reading SOPs or drafting an order is safe; saving/confirming a booking commits seed stock & price |
| **Human in between** | The hatchery owner must approve seed allocations, delivery dates, and discounts |
| **Hard to test** | Changing sales chat prompts should never corrupt how approved orders are persisted |

---

## 3. Hand-off Through Shared State (`HatcheryApprovalState`)

Agents never talk directly; they pass a validated **relay baton** (`order`) through the graph state:

```python
class HatcheryApprovalState(TypedDict, total=False):
    message: str                  # Raw farmer message
    username: str                 # Portal user
    order: dict                   # Validated SeedOrder + INR pricing + one-line summary
    approved: bool                # Owner decision ("yes" / "no")
    owner_note: str               # Optional owner remarks
    saved_record: dict            # Written by Operations only after approval
    reply: str                    # Final farmer-facing response
```

---

## 4. Checkpoints, `interrupt()` & `Command(resume=...)`

```mermaid
flowchart LR
    START([START]) --> Sales["sales<br/>Extract SeedOrder + Price"]
    Sales --> Owner["owner_approval<br/>interrupt(order)"]
    Owner -->|approved == True| Ops["operations<br/>save_order() -> CSV + SQLite"]
    Owner -->|approved == False| Dec["decline<br/>Polite reply (nothing saved)"]
    Ops --> END([END])
    Dec --> END
```

### Critical Safety Rules
1. **Compile with a Checkpointer** (`InMemorySaver()` in CLI, SQLite `approval_requests` checkpoints in the Web Prototype) and pass a consistent `thread_id` in `config`.
2. **Never save before `interrupt()`**: When `Command(resume=...)` runs, LangGraph re-executes the paused node (`owner_approval`) from its first line. Putting `save_order()` in a separate `operations` node *after* `owner_approval` guarantees zero duplicate or unapproved writes.
3. **One-line Owner Summary**: Show who, phone, quantity, species/stage, district, date, discount, and total INR so a busy owner can decide `yes` or `no` immediately.

---

## 5. Running & Testing Day 7

```bash
# Run automated 3-scenario demo (Approve, Decline, Invalid Pydantic rejection)
python day7/task7.py

# Run interactive terminal loop (enter custom bookings and approve/reject live)
python day7/app.py
```

### Expected Outcomes
- **Valid booking + Owner `yes`**: `sales` validates `SeedOrder`, `owner_approval` pauses with `__interrupt__`, `Command(resume="yes")` routes to `operations`, 1 row is written to `day7/data/orders.csv` and `hatchery.db`.
- **Valid booking + Owner `no`**: Routes to `decline`, polite reply sent, **zero rows added** to CSV or SQLite.
- **Invalid product** (e.g., `"I want 3 donuts for Friday"`): Rejected at `sales` validation before the owner is ever interrupted.
