#!/usr/bin/env python3
# DriveReady OPC 2026 - Agentic AI in Aquaculture
# Roll Number: 24P31A4281
# Unified Localhost Web Application with Role-Based Authentication & SQLite
# Domain: Hanuman Sri Hatcharies / Coastal Andhra Pradesh

import os
import sys
import json
import uuid
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
from datetime import datetime

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Import domain components from daily modules & database
import database
from day2.task2 import SPECIES_CATALOG, WATER_STANDARDS
from day5.task5 import HATCHERY_SOPS
from day6.task6 import graph, check_water_parameters, calculate_batch_math, get_stage_feeding_regime, get_disease_biosecurity_sop
from day7.tools import save_order as day7_save_order
from day7.graph import extract_seed_order, Command as Day7Command, graph as day7_graph
from chatbot_engine import answer_hatchery_or_internet_query

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", 5000))

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True

class HatcheryAppHandler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html_content, status=200):
        body = html_content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._send_html(HTML_TEMPLATE)
        elif path == "/api/species":
            self._send_json(SPECIES_CATALOG)
        elif path == "/api/standards":
            self._send_json(WATER_STANDARDS)
        elif path == "/api/sops":
            query = urllib.parse.parse_qs(parsed.query).get("q", [""])[0].lower()
            if query:
                results = [
                    s for s in HATCHERY_SOPS
                    if query in s["title"].lower() or query in s["doc"].lower()
                ]
            else:
                results = HATCHERY_SOPS
            self._send_json(results)
        elif path == "/api/bookings":
            username = urllib.parse.parse_qs(parsed.query).get("username", [""])[0]
            role = urllib.parse.parse_qs(parsed.query).get("role", ["admin"])[0]
            if role == "admin" or not username:
                self._send_json(database.get_all_bookings())
            else:
                self._send_json(database.get_user_bookings(username))
        elif path == "/api/users":
            self._send_json(database.get_all_users())
        elif path == "/api/water-logs":
            self._send_json(database.get_recent_water_logs())
        elif path == "/api/batch-history":
            self._send_json(database.get_recent_batch_calculations())
        elif path == "/api/db/stats":
            self._send_json(database.get_database_stats())
        elif path == "/api/chat-history":
            session_id = urllib.parse.parse_qs(parsed.query).get("session_id", ["default_session"])[0]
            self._send_json(database.get_chat_history(session_id))
        elif path == "/api/approvals":
            qs = urllib.parse.parse_qs(parsed.query)
            username = qs.get("username", [""])[0]
            role = qs.get("role", ["admin"])[0]
            status_filter = qs.get("status", [None])[0]
            self._send_json(database.get_approval_requests(username=username, role=role, status=status_filter))
        else:
            self._send_json({"error": "Endpoint not found"}, status=404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        try:
            data = json.loads(raw_body)
        except Exception:
            data = {}

        # 1. Authentication Endpoints
        if path == "/api/auth/login":
            username = data.get("username", "").strip()
            password = data.get("password", "").strip()
            user = database.authenticate_user(username, password)
            if user:
                self._send_json({"success": True, "user": user})
            else:
                self._send_json({"success": False, "error": "Invalid username or password. Demo accounts: admin / admin123 or farmer / farmer123"}, status=401)

        elif path == "/api/auth/register":
            username = data.get("username", "").strip()
            password = data.get("password", "").strip()
            full_name = data.get("full_name", "").strip()
            phone = data.get("phone", "").strip()
            district = data.get("district", "Konaseema")
            role = data.get("role", "user")

            if not username or not password or not full_name:
                self._send_json({"success": False, "error": "Username, password and full name are required."}, status=400)
                return

            new_user = database.register_user(username, password, full_name, phone, district, role)
            if new_user:
                self._send_json({"success": True, "user": new_user})
            else:
                self._send_json({"success": False, "error": f"Username '{username}' already exists."}, status=400)

        # 2. Multi-Agent Chat (With Live Internet & Bilingual Engine)
        elif path == "/api/chat":
            message = data.get("message", "").strip()
            username = data.get("username", "guest")
            if not message:
                self._send_json({"error": "Empty message"}, status=400)
                return

            # Execute enhanced Bilingual & Internet Knowledge Engine
            result = answer_hatchery_or_internet_query(message, username=username)
            dept = result.get("department", "Information Desk")
            intent = result.get("intent", "general")
            reply = result.get("reply", "")

            # Persist chat turn to SQLite
            database.log_chat_message(role="user", message=message, session_id=f"user_{username}", username=username)
            database.log_chat_message(role="assistant", message=reply, department=dept, intent=intent, session_id=f"user_{username}", username=username)

            self._send_json({
                "message": message,
                "intent": intent,
                "department": dept,
                "reply": reply,
                "language": result.get("language", "en"),
                "source": result.get("source", "Hatchery Knowledge Base"),
                "checkpoint": result.get("checkpoint"),
                "timestamp": datetime.now().strftime("%H:%M:%S")
            })

        # 3. Water Quality Check
        elif path == "/api/water-check":
            tank_id = data.get("tank_id", "LRT-Tank-01")
            temp = float(data.get("temperature", 28.5))
            sal = float(data.get("salinity", 30.0))
            ph = float(data.get("ph", 8.0))
            do = float(data.get("do", 6.0))
            ammonia = float(data.get("ammonia", 0.05))

            diagnosis = check_water_parameters(temp, sal, ph, do, ammonia)
            is_optimal = "OPTIMAL" in diagnosis
            status_text = "OPTIMAL" if is_optimal else ("CRITICAL" if "CRITICAL" in diagnosis else "ALERT")

            logged_row = database.add_water_log(
                tank_id=tank_id, temp=temp, sal=sal, ph=ph, do=do, ammonia=ammonia,
                status=status_text, diagnosis=diagnosis
            )

            self._send_json({
                "optimal": is_optimal,
                "status": status_text,
                "diagnosis": diagnosis,
                "log_entry": logged_row,
                "readings": {"temperature": temp, "salinity": sal, "ph": ph, "do": do, "ammonia": ammonia}
            })

        # 4. Production Math Yield
        elif path == "/api/calculate-yield":
            tanks = int(data.get("tanks", 10))
            vol = float(data.get("volume", 20000))
            density = float(data.get("density", 100))
            survival = float(data.get("survival", 60))

            calc_row = database.add_batch_calculation(tanks, vol, density, survival)
            self._send_json({
                "batch_code": calc_row["batch_code"],
                "total_volume_liters": calc_row["total_water_volume_liters"],
                "total_nauplii": calc_row["initial_nauplii_stocked"],
                "total_nauplii_millions": round(calc_row["initial_nauplii_stocked"] / 1_000_000, 2),
                "estimated_pl": calc_row["estimated_pl_production"],
                "estimated_pl_millions": round(calc_row["estimated_pl_production"] / 1_000_000, 2),
                "summary": f"{tanks} tanks x {vol:,.0f} L = {calc_row['total_water_volume_liters']:,.0f} L water | {calc_row['initial_nauplii_stocked']/1_000_000:.2f}M Nauplii @ {survival}% = {calc_row['estimated_pl_production']/1_000_000:.2f}M PL"
            })

        # 5. Bookings CRUD & Day 7 Owner Approval Checkpoints
        elif path == "/api/book":
            farmer_name = data.get("farmer_name", "").strip()
            phone = data.get("phone", "").strip()
            district = data.get("district", "Konaseema")
            species = data.get("species", "Litopenaeus vannamei")
            pl_stage = data.get("pl_stage", "PL12")
            quantity = float(data.get("quantity_lakhs", 1.0))
            discount_pct = float(data.get("discount_percent", 0.0) or 0.0)
            delivery_date = data.get("delivery_date", datetime.now().strftime("%Y-%m-%d"))
            username = data.get("username", "farmer")
            require_approval = data.get("require_approval", True)

            if require_approval:
                try:
                    order_dict = extract_seed_order(
                        "",
                        structured_override={
                            "farmer_name": farmer_name,
                            "phone": phone,
                            "district": district,
                            "species": species,
                            "pl_stage": pl_stage,
                            "quantity_lakhs": quantity,
                            "delivery_date": delivery_date,
                            "discount_percent": discount_pct,
                        },
                    )
                    order_dict["username"] = username
                    thread_id = f"book-{uuid.uuid4().hex[:10]}"
                    cp = database.create_approval_checkpoint(
                        thread_id=thread_id,
                        username=username,
                        source="booking_form",
                        raw_message=f"Booking form: {order_dict['summary_line']}",
                        order_dict=order_dict,
                        summary_line=order_dict["summary_line"],
                    )
                    self._send_json({"success": True, "interrupted": True, "checkpoint": cp})
                except Exception as e:
                    self._send_json({"success": False, "error": str(e)}, status=400)
            else:
                record = database.add_booking(farmer_name, phone, district, species, pl_stage, quantity, delivery_date, username)
                self._send_json({"success": True, "interrupted": False, "record": record})

        elif path == "/api/approvals/submit":
            message = data.get("message", "").strip()
            username = data.get("username", "farmer")
            if not message:
                self._send_json({"success": False, "error": "Please enter an order message for Sales extraction."}, status=400)
                return
            try:
                order_dict = extract_seed_order(message)
                order_dict["username"] = username
                thread_id = f"hitl-{uuid.uuid4().hex[:10]}"
                cp = database.create_approval_checkpoint(
                    thread_id=thread_id,
                    username=username,
                    source="day7_playground",
                    raw_message=message,
                    order_dict=order_dict,
                    summary_line=order_dict["summary_line"],
                )
                self._send_json({"success": True, "interrupted": True, "checkpoint": cp})
            except Exception as e:
                self._send_json({"success": False, "stopped_at": "sales", "error": str(e)}, status=400)

        elif path == "/api/approvals/decide":
            role = data.get("role", "user")
            if role != "admin":
                self._send_json({"success": False, "error": "Forbidden: Only Hatchery Owner / Admin can approve or decline orders."}, status=403)
                return
            thread_id = data.get("thread_id", "").strip()
            decision = str(data.get("decision", "no")).strip().lower()
            owner_note = data.get("owner_note", "").strip()
            decided_by = data.get("decided_by", "eswar")

            cp = database.get_approval_by_thread(thread_id)
            if not cp:
                self._send_json({"success": False, "error": f"Checkpoint '{thread_id}' not found."}, status=404)
                return
            if cp["status"] != "PENDING":
                self._send_json({"success": False, "error": f"Checkpoint already resolved as {cp['status']}."}, status=400)
                return

            approved = decision in ("yes", "y", "approve", "approved", "true")
            order = dict(cp["order"])
            order.setdefault("username", cp["username"])
            booking_id = ""

            if approved:
                saved = day7_save_order(order, sync_sqlite=True)
                booking_id = saved["booking_id"]
                note_txt = f" (Owner note: {owner_note})" if owner_note else ""
                reply = (
                    f"Confirmed, {saved['farmer_name']}! Booking ID {booking_id} saved to SQLite & orders.csv: "
                    f"{saved['quantity_lakhs']}L {saved['species']} ({saved['pl_stage']}) for {saved['district']} "
                    f"on {saved['delivery_date']}, Rs {saved['total_inr']:,.0f}.{note_txt}"
                )
            else:
                reason = f" Reason: {owner_note}" if owner_note else ""
                reply = (
                    f"Declined by owner. No booking was saved for {order.get('farmer_name', 'customer')} "
                    f"({order.get('quantity_lakhs', '?')}L {order.get('species', 'seed')}).{reason}"
                )

            updated = database.resolve_approval_checkpoint(
                thread_id=thread_id,
                approved=approved,
                owner_note=owner_note,
                decided_by=decided_by,
                booking_id=booking_id,
                reply=reply,
            )
            self._send_json({"success": True, "approved": approved, "checkpoint": updated, "reply": reply})

        elif path == "/api/bookings/update-status":
            booking_id = data.get("booking_id")
            new_status = data.get("status")
            pcr_status = data.get("pcr_status")
            success = database.update_booking_status(booking_id, new_status, pcr_status)
            self._send_json({"success": success})

        elif path == "/api/bookings/delete":
            booking_id = data.get("id")
            success = database.delete_booking(booking_id)
            self._send_json({"success": success})

        # 6. SQL Query Studio
        elif path == "/api/db/query":
            query = data.get("query", "")
            result = database.execute_custom_sql(query)
            self._send_json(result)

        # 7. Regression Evaluation Suite
        elif path == "/api/run-tests":
            from day3.task3 import simulate_hatchery_response
            cases = [
                {"id": 1, "query": "What is the recommended temperature and salinity for rearing L. vannamei post-larvae?", "expected": "28", "category": "Water Quality"},
                {"id": 2, "query": "What should be fed to shrimp larvae during the Zoea stage?", "expected": "Chaetoceros", "category": "Larval Nutrition"},
                {"id": 3, "query": "When should Artemia nauplii live feed be introduced in larval rearing?", "expected": "Mysis", "category": "Larval Nutrition"},
                {"id": 4, "query": "How do you calculate post-larvae production from 200000 liters at 100 nauplii per liter with 60% survival?", "expected": "12", "category": "Production Math"},
                {"id": 5, "query": "Name three major shrimp viral and microsporidian pathogens to screen before seed dispatch.", "expected": "WSSV", "category": "Biosecurity"},
                {"id": 6, "query": "Which statutory authority in India regulates coastal shrimp hatchery registration and quality?", "expected": "Coastal Aquaculture Authority", "category": "Regulatory"}
            ]

            test_results = []
            passed_count = 0
            for c in cases:
                ans = simulate_hatchery_response(c["query"])
                is_pass = c["expected"].lower() in ans.lower()
                if is_pass:
                    passed_count += 1
                test_results.append({
                    "id": c["id"],
                    "category": c["category"],
                    "query": c["query"],
                    "expected": c["expected"],
                    "answer_snippet": ans[:100] + "...",
                    "status": "PASS" if is_pass else "FAIL"
                })

            # Day 7 Approval Graph checks
            d7_cases = []
            try:
                t7_thread = f"test-{uuid.uuid4().hex[:8]}"
                res_pause = day7_graph.invoke(
                    {"message": "I'm TestFarmer from Konaseema, phone 9848011223, 2 lakhs Vannamei PL12 for 2026-12-25"},
                    {"configurable": {"thread_id": t7_thread}},
                )
                paused_ok = "__interrupt__" in res_pause
                d7_cases.append({
                    "id": 7,
                    "category": "Day 7 HITL Interrupt",
                    "query": "Sales extracts order -> owner_approval pauses with __interrupt__",
                    "expected": "__interrupt__ payload present",
                    "answer_snippet": res_pause["__interrupt__"][0].value["summary"] if paused_ok else "No interrupt",
                    "status": "PASS" if paused_ok else "FAIL",
                })
                if paused_ok:
                    passed_count += 1

                res_no = day7_graph.invoke(Day7Command(resume="no"), {"configurable": {"thread_id": t7_thread}})
                declined_ok = res_no.get("approved") is False and "couldn't" in res_no.get("reply", "").lower() or "could not" in res_no.get("reply", "").lower()
                d7_cases.append({
                    "id": 8,
                    "category": "Day 7 Command(resume='no')",
                    "query": "Owner declines -> routes to decline node without saving",
                    "expected": "approved=False & polite decline reply",
                    "answer_snippet": res_no.get("reply", "")[:100],
                    "status": "PASS" if declined_ok else "FAIL",
                })
                if declined_ok:
                    passed_count += 1
            except Exception as exc:
                d7_cases.append({
                    "id": 7,
                    "category": "Day 7 HITL",
                    "query": "Interrupt & Resume test",
                    "expected": "PASS",
                    "answer_snippet": str(exc),
                    "status": "FAIL",
                })

            try:
                extract_seed_order("I want 3 donuts for Friday")
                bad_rejected = False
                bad_msg = "Unexpectedly accepted"
            except Exception as exc:
                bad_rejected = True
                bad_msg = str(exc)[:100]
            if bad_rejected:
                passed_count += 1
            d7_cases.append({
                "id": 9,
                "category": "Day 7 Pydantic Guardrail",
                "query": "I want 3 donuts for Friday",
                "expected": "ValidationError before owner_approval",
                "answer_snippet": bad_msg,
                "status": "PASS" if bad_rejected else "FAIL",
            })

            all_results = test_results + d7_cases
            total_tests = len(all_results)

            self._send_json({
                "total": total_tests,
                "passed": passed_count,
                "accuracy": f"{(passed_count/total_tests)*100:.1f}%",
                "results": all_results
            })
        else:
            self._send_json({"error": "Unknown POST route"}, status=404)

# ==============================================================================
# EMBEDDED SINGLE PAGE APPLICATION (UI) WITH FULL AUTH & RBAC
# ==============================================================================
HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Hanuman Sri Hatcharies | Enterprise AI Aquaculture Platform</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap');
    body { font-family: 'Plus Jakarta Sans', sans-serif; background-color: #070d1e; color: #e2e8f0; }
    .glass { background: rgba(13, 22, 44, 0.82); backdrop-filter: blur(14px); border: 1px solid rgba(255, 255, 255, 0.08); }
    .tab-active { background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%); color: #ffffff; border-color: #38bdf8; shadow: 0 4px 12px rgba(2, 132, 199, 0.3); }
    .gold-badge { background: linear-gradient(135deg, rgba(245, 158, 11, 0.2), rgba(217, 119, 6, 0.2)); border: 1px solid rgba(245, 158, 11, 0.4); color: #fbbf24; }
    .emerald-badge { background: linear-gradient(135deg, rgba(16, 185, 129, 0.2), rgba(5, 150, 105, 0.2)); border: 1px solid rgba(16, 185, 129, 0.4); color: #34d399; }
    .modal-backdrop { background: rgba(3, 7, 18, 0.85); backdrop-filter: blur(8px); }
  </style>
</head>
<body class="min-h-screen flex flex-col antialiased">

  <!-- Top Announcement Bar -->
  <div class="bg-gradient-to-r from-cyan-950 via-slate-900 to-blue-950 px-6 py-1.5 text-[11px] text-slate-300 border-b border-slate-800 flex justify-between items-center">
    <div class="flex items-center gap-2">
      <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
      <span><b>Hanuman Sri Hatcharies</b> &bull; Coastal Aquaculture Authority (CAA) Reg. AP-HATCH-2026-088 &bull; MPEDA Certified</span>
    </div>
    <div class="flex items-center gap-4 text-slate-400">
      <span>Andhra Pradesh Aquaculture Hub</span>
      <span>24/7 Operations Desk</span>
    </div>
  </div>

  <!-- Header -->
  <header class="glass sticky top-0 z-40 px-6 py-3.5 flex flex-wrap items-center justify-between border-b border-slate-800 shadow-xl">
    <div class="flex items-center space-x-3">
      <div class="w-11 h-11 rounded-2xl bg-gradient-to-tr from-cyan-500 via-blue-600 to-indigo-600 flex items-center justify-center text-2xl shadow-lg shadow-cyan-500/25 ring-2 ring-cyan-400/30">
        🦐
      </div>
      <div>
        <div class="flex items-center gap-2">
          <h1 class="text-xl font-extrabold text-white tracking-tight">Hanuman Sri Hatcharies</h1>
          <span id="role-pill" class="text-[10px] font-bold px-2.5 py-0.5 rounded-full gold-badge flex items-center gap-1">
            <i class="fa-solid fa-crown text-[9px]"></i> <span id="role-pill-text">Admin: Full Access</span>
          </span>
        </div>
        <p class="text-xs text-slate-400">Enterprise AI Hatchery Management &bull; Roll: <b>24P31A4281</b></p>
      </div>
    </div>

    <!-- User Profile & Action Bar -->
    <div class="flex items-center gap-3 text-xs">
      <!-- Database status indicator -->
      <div class="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900/90 border border-slate-800">
        <i class="fa-solid fa-database text-cyan-400"></i>
        <span>DB: <b id="hdr-db-name" class="text-slate-200">hatchery.db</b> (<span id="hdr-db-size" class="text-cyan-300">32 KB</span>)</span>
      </div>

      <!-- Current User Badge -->
      <div class="flex items-center gap-2.5 px-3.5 py-1.5 rounded-xl bg-slate-900 border border-slate-800">
        <div id="user-avatar" class="w-7 h-7 rounded-lg bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center font-bold text-white text-xs">
          E
        </div>
        <div>
          <p id="user-display-name" class="font-bold text-slate-200 text-xs leading-none">Eswar (Admin)</p>
          <p id="user-display-role" class="text-[10px] text-amber-400 font-semibold leading-none mt-1">Super Admin &bull; Full Access</p>
        </div>
      </div>

      <!-- Switch/Login Button -->
      <button onclick="openLoginModal()" class="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold border border-slate-700 flex items-center gap-1.5 transition">
        <i class="fa-solid fa-arrow-right-arrow-left text-cyan-400"></i> Switch Role
      </button>

      <button onclick="logout()" class="px-3 py-1.5 rounded-xl bg-rose-950/60 hover:bg-rose-900 text-rose-300 font-semibold border border-rose-800/50 flex items-center gap-1.5 transition">
        <i class="fa-solid fa-power-off text-xs"></i> Logout
      </button>
    </div>
  </header>

  <!-- Role Notification Alert Bar -->
  <div id="role-banner" class="bg-gradient-to-r from-amber-500/10 via-amber-500/5 to-transparent border-b border-amber-500/20 px-6 py-2 text-xs flex items-center justify-between text-amber-300">
    <div class="flex items-center gap-2">
      <i class="fa-solid fa-shield-halved text-amber-400"></i>
      <span>Logged in as <b>Full Access Administrator (Eswar)</b>. All privileges active: SQL Studio, Booking Approvals, Water Overrides, User Management.</span>
    </div>
    <span class="text-[11px] text-amber-400/80">Permission Level: <b>Root / SuperAdmin</b></span>
  </div>

  <!-- Navigation Tabs (Dynamic per Role) -->
  <nav class="bg-slate-900/90 border-b border-slate-800 px-6 flex gap-2 overflow-x-auto py-2.5 sticky top-[73px] z-30">
    <!-- Admin & User shared tabs -->
    <button onclick="setTab('chat')" id="tab-btn-chat" class="tab-btn px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2 tab-active">
      <i class="fa-solid fa-robot text-cyan-400"></i> AI Hatchery Advisor
    </button>
    <button onclick="setTab('approvals')" id="tab-btn-approvals" class="tab-btn px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-stamp text-amber-400"></i> Owner Approval (Day 7)
      <span id="pending-badge" class="hidden px-1.5 py-0.5 rounded-full bg-amber-500 text-slate-950 font-extrabold text-[10px]">0</span>
    </button>
    <button onclick="setTab('bookings')" id="tab-btn-bookings" class="tab-btn px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-clipboard-list text-emerald-400"></i> <span id="tab-bookings-label">Seed Bookings Manager</span>
    </button>
    <button onclick="setTab('water')" id="tab-btn-water" class="tab-btn px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-droplet text-cyan-400"></i> Water Quality Guard
    </button>
    <button onclick="setTab('calculator')" id="tab-btn-calculator" class="tab-btn px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-calculator text-indigo-400"></i> Production Math
    </button>

    <!-- Admin-only tabs -->
    <button onclick="setTab('database')" id="tab-btn-database" class="admin-only tab-btn px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-database text-amber-400"></i> SQLite Studio (Admin)
    </button>
    <button onclick="setTab('users')" id="tab-btn-users" class="admin-only tab-btn px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-users text-blue-400"></i> Users & Farmers (Admin)
    </button>

    <!-- Shared Reference tabs -->
    <button onclick="setTab('sops')" id="tab-btn-sops" class="tab-btn px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-book-medical text-rose-400"></i> SOPs & Biosecurity
    </button>
    <button onclick="setTab('tests')" id="tab-btn-tests" class="tab-btn px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-vial-circle-check text-purple-400"></i> Regression Suite
    </button>
  </nav>

  <!-- Main Content Container -->
  <main class="flex-1 max-w-7xl w-full mx-auto p-4 md:p-6 space-y-6">

    <!-- 1. MULTI-AGENT CHAT TAB -->
    <div id="tab-chat" class="tab-panel">
      <div class="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div class="lg:col-span-3 glass rounded-2xl flex flex-col h-[72vh] shadow-2xl border border-slate-800">
          <div class="p-4 border-b border-slate-800 flex items-center justify-between">
            <div class="flex items-center gap-2.5">
              <span class="w-3 h-3 rounded-full bg-cyan-400 animate-ping"></span>
              <span class="font-bold text-sm text-white">Dynamic Multi-Agent Router (SQLite Connected)</span>
            </div>
            <span class="text-xs text-slate-400">Bilingual Engine: English & Telugu (తెలుగు)</span>
          </div>

          <div id="chat-messages" class="flex-1 overflow-y-auto p-4 space-y-4">
            <div class="flex gap-3">
              <div class="w-8 h-8 rounded-xl bg-cyan-600 flex items-center justify-center shrink-0 text-sm shadow-md">🦐</div>
              <div class="bg-slate-800/80 p-4 rounded-2xl rounded-tl-none max-w-2xl text-xs sm:text-sm border border-slate-700/60 shadow-lg">
                <p class="font-bold text-cyan-300 mb-1 flex items-center gap-1.5">
                  Hanuman Sri Hatcharies Assistant
                  <span class="text-[10px] bg-cyan-500/20 text-cyan-400 px-2 py-0.5 rounded font-mono">Autonomous Supervisor</span>
                </p>
                <p class="text-slate-200 leading-relaxed">Namaste! Welcome to Hanuman Sri Hatcharies. How may I assist your aquaculture operations today? You can ask in English or Telugu (తెలుగు).</p>
                
                <div class="mt-3 flex flex-wrap gap-2 text-xs">
                  <button onclick="sendQuickPrompt('What is the microalgae feeding schedule for Zoea 2?')" class="px-2.5 py-1.5 bg-slate-900 hover:bg-slate-700 rounded-lg text-cyan-300 border border-slate-700/80 transition">🌱 Zoea Feeding</button>
                  <button onclick="sendQuickPrompt('DO is 4.1 mg/L and ammonia is 0.15 mg/L in tank 3. What to do?')" class="px-2.5 py-1.5 bg-slate-900 hover:bg-slate-700 rounded-lg text-rose-300 border border-slate-700/80 transition">⚠️ Emergency Water Alert</button>
                  <button onclick="sendQuickPrompt('వనామి PL12 సీడ్ ధర ఎంత? కొవ్వూరు చెరువుకు పంపగలరా?')" class="px-2.5 py-1.5 bg-slate-900 hover:bg-slate-700 rounded-lg text-amber-300 border border-slate-700/80 transition">🇮🇳 తెలుగు ఎంక్వైరీ</button>
                  <button onclick="sendQuickPrompt('I am Ravi from Konaseema, phone 9848011223, I want to book 5 lakhs of Vannamei PL12 for 2026-12-24')" class="px-2.5 py-1.5 bg-slate-900 hover:bg-slate-700 rounded-lg text-emerald-300 border border-slate-700/80 transition">📦 Draft Order (Day 7 HITL)</button>
                </div>
              </div>
            </div>
          </div>

          <form onsubmit="handleChatSubmit(event)" class="p-3.5 border-t border-slate-800 flex gap-2.5 bg-slate-900/60">
            <input id="chat-input" type="text" placeholder="Ask anything in English or Telugu (తెలుగు) - Real-time Internet Web Search Enabled..." class="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-4 py-2.5 text-xs sm:text-sm focus:outline-none focus:border-cyan-500 text-white placeholder-slate-500">
            <button type="submit" class="bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white px-5 py-2.5 rounded-xl text-xs sm:text-sm font-semibold transition flex items-center gap-2 shadow-lg shadow-cyan-600/30">
              <span>Send</span> <i class="fa-solid fa-paper-plane text-xs"></i>
            </button>
          </form>
        </div>

        <!-- Sidebar / Active Role Panel -->
        <div class="glass rounded-2xl p-5 space-y-4 border border-slate-800">
          <div class="p-3.5 rounded-xl bg-slate-900 border border-slate-800">
            <p class="text-[11px] font-bold uppercase tracking-wider text-slate-400">Current Session</p>
            <p id="side-user-name" class="text-sm font-bold text-white mt-1">Eswar</p>
            <span id="side-role-badge" class="mt-1 inline-block text-[10px] font-bold px-2 py-0.5 rounded gold-badge">Administrator (Full Access)</span>
          </div>

          <h2 class="text-xs font-bold uppercase tracking-wider text-slate-400">Specialist Routing Nodes</h2>
          <div class="space-y-2.5 text-xs">
            <div class="p-3 bg-slate-900/80 rounded-xl border border-cyan-500/20">
              <p class="font-bold text-cyan-400 flex items-center gap-1.5"><i class="fa-solid fa-flask"></i> Operations Specialist</p>
              <p class="text-slate-400 text-[11px] mt-0.5">Zoea microalgae, Artemia feed, stocking density.</p>
            </div>
            <div class="p-3 bg-slate-900/80 rounded-xl border border-rose-500/20">
              <p class="font-bold text-rose-400 flex items-center gap-1.5"><i class="fa-solid fa-shield-virus"></i> Water Quality & Lab Specialist</p>
              <p class="text-slate-400 text-[11px] mt-0.5">DO, ammonia, WSSV, EHP, AHPND PCR tests.</p>
            </div>
            <div class="p-3 bg-slate-900/80 rounded-xl border border-emerald-500/20">
              <p class="font-bold text-emerald-400 flex items-center gap-1.5"><i class="fa-solid fa-truck-fast"></i> Sales & Logistics Specialist</p>
              <p class="text-slate-400 text-[11px] mt-0.5">AP district delivery, pricing, SeedOrder extraction.</p>
            </div>
            <div class="p-3 bg-slate-900/80 rounded-xl border border-amber-500/30">
              <p class="font-bold text-amber-400 flex items-center gap-1.5"><i class="fa-solid fa-stamp"></i> Day 7 Owner Approval Gate</p>
              <p class="text-slate-400 text-[11px] mt-0.5"><code>interrupt()</code> pauses every booking until Owner clicks Approve.</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 1B. DAY 7 OWNER APPROVAL & HAND-OFF PIPELINE TAB -->
    <div id="tab-approvals" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6 border border-slate-800 space-y-6">
        <div class="flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
          <div>
            <h2 class="text-lg font-bold text-white flex items-center gap-2">
              <i class="fa-solid fa-stamp text-amber-400"></i> Day 7 Human-in-the-Loop (HITL) · Owner Approval Graph
            </h2>
            <p class="text-xs text-slate-400">Rule: <b>"Nothing is saved to SQLite or orders.csv until the Hatchery Owner says yes."</b> Drafts pause at <code>owner_approval</code> via <code>interrupt()</code>.</p>
          </div>
          <button onclick="loadApprovals()" class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 rounded-lg text-cyan-300 text-xs font-semibold border border-slate-700">
            <i class="fa-solid fa-rotate"></i> Refresh Checkpoints
          </button>
        </div>

        <!-- Visual 4-Node LangGraph Diagram -->
        <div class="p-4 rounded-2xl bg-slate-950/80 border border-slate-800">
          <p class="text-[11px] font-bold uppercase tracking-wider text-slate-400 mb-3">4-Node Approval State Graph (<code>START &rarr; sales &rarr; owner_approval &rarr; operations / decline &rarr; END</code>)</p>
          <div class="flex flex-wrap items-center gap-2 text-xs font-mono">
            <span id="gnode-start" class="px-3 py-1.5 rounded-full bg-slate-800 border border-slate-600 text-slate-200">START</span>
            <i class="fa-solid fa-arrow-right text-slate-500"></i>
            <span id="gnode-sales" class="px-3.5 py-2 rounded-xl bg-cyan-950/60 border border-cyan-500/40 text-cyan-300">1. sales<br><span class="text-[10px] text-slate-400">SeedOrder + Price</span></span>
            <i class="fa-solid fa-arrow-right text-slate-500"></i>
            <span id="gnode-owner" class="px-3.5 py-2 rounded-xl bg-amber-500/20 border-2 border-amber-400 text-amber-300 font-bold">2. owner_approval<br><span class="text-[10px] text-amber-200/80">interrupt() checkpoint</span></span>
            <i class="fa-solid fa-code-branch text-slate-500"></i>
            <div class="flex flex-col gap-1.5">
              <span id="gnode-ops" class="px-3 py-1 rounded-xl bg-emerald-950/50 border border-emerald-500/40 text-emerald-300">yes &rarr; 3a. operations (Save SQLite + CSV)</span>
              <span id="gnode-dec" class="px-3 py-1 rounded-xl bg-rose-950/50 border border-rose-500/40 text-rose-300">no &rarr; 3b. decline (Polite reply, 0 writes)</span>
            </div>
          </div>
        </div>

        <!-- Day 7 Natural Language Draft Tester -->
        <div class="p-5 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-3">
          <div class="flex items-center justify-between flex-wrap gap-2">
            <h3 class="text-sm font-bold text-white flex items-center gap-2">
              <i class="fa-solid fa-wand-magic-sparkles text-cyan-400"></i> Submit Natural-Language Order to Sales Agent (Test Validation &amp; Interrupt)
            </h3>
            <div class="flex gap-2 text-[11px]">
              <button type="button" onclick="fillApprovalTest('I am Prasad from Konaseema, phone 9849011223, 5 lakhs Vannamei PL12 for 2026-12-24 with 10% discount')" class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-emerald-300 border border-slate-700">Valid + 10% Discount</button>
              <button type="button" onclick="fillApprovalTest('I want 3 donuts for Friday')" class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-rose-300 border border-slate-700">Invalid Item (&quot;3 donuts&quot;)</button>
            </div>
          </div>
          <form onsubmit="submitApprovalDraft(event)" class="flex flex-col sm:flex-row gap-2.5">
            <input id="hitl-draft-input" type="text" placeholder="e.g. I'm Ravi from Bapatla, phone 9440123456, 3 lakhs Black Tiger PL15 for 2026-12-28" class="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-4 py-2.5 text-xs text-white">
            <button type="submit" class="bg-amber-600 hover:bg-amber-500 text-white px-5 py-2.5 rounded-xl text-xs font-bold transition flex items-center justify-center gap-2">
              <i class="fa-solid fa-play"></i> Run Sales &amp; Pause
            </button>
          </form>
          <div id="hitl-submit-feedback" class="hidden p-3 rounded-xl text-xs"></div>
        </div>

        <!-- Pending & Resolved Checkpoints Queue -->
        <div class="space-y-3">
          <h3 class="text-xs font-bold uppercase tracking-wider text-slate-400">Paused &amp; Resolved Checkpoints (SQLite <code>approval_requests</code>)</h3>
          <div id="approvals-list" class="space-y-3">
            <p class="text-xs text-slate-500">Loading checkpoints...</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 2. SQL DATABASE STUDIO TAB (ADMIN ONLY) -->
    <div id="tab-database" class="tab-panel hidden space-y-6">
      <!-- Admin Notice -->
      <div class="flex items-center justify-between p-4 rounded-2xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs">
        <div class="flex items-center gap-2.5">
          <i class="fa-solid fa-crown text-amber-400 text-sm"></i>
          <span><b>Admin Privilege Granted:</b> You have full read/write SQL query access to the underlying <code>hatchery.db</code> database.</span>
        </div>
        <span class="font-mono text-[11px] bg-amber-500/20 px-2 py-0.5 rounded">SQLite 3.x</span>
      </div>

      <!-- Database KPIs -->
      <div class="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div class="glass p-4 rounded-2xl text-center border border-slate-800">
          <p class="text-xs text-slate-400">Total Bookings</p>
          <p id="kpi-bookings" class="text-2xl font-bold text-cyan-400 mt-1">-</p>
        </div>
        <div class="glass p-4 rounded-2xl text-center border border-slate-800">
          <p class="text-xs text-slate-400">Total Seed Ordered</p>
          <p id="kpi-lakhs" class="text-2xl font-bold text-emerald-400 mt-1">-</p>
        </div>
        <div class="glass p-4 rounded-2xl text-center border border-slate-800">
          <p class="text-xs text-slate-400">Estimated Revenue</p>
          <p id="kpi-revenue" class="text-2xl font-bold text-amber-400 mt-1">-</p>
        </div>
        <div class="glass p-4 rounded-2xl text-center border border-slate-800">
          <p class="text-xs text-slate-400">Registered Users</p>
          <p id="kpi-users" class="text-2xl font-bold text-blue-400 mt-1">-</p>
        </div>
        <div class="glass p-4 rounded-2xl text-center border border-slate-800 col-span-2 md:col-span-1">
          <p class="text-xs text-slate-400">SQLite Database File</p>
          <p id="kpi-size" class="text-2xl font-bold text-purple-400 mt-1">-</p>
        </div>
      </div>

      <!-- SQL Query Runner -->
      <div class="glass rounded-2xl p-6 space-y-4 border border-slate-800 shadow-xl">
        <div class="flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
          <div>
            <h2 class="text-lg font-bold text-white flex items-center gap-2">
              <i class="fa-solid fa-terminal text-amber-400"></i> Interactive SQLite Query Runner
            </h2>
            <p class="text-xs text-slate-400">Run queries against <code>seed_bookings</code>, <code>water_logs</code>, <code>users</code>, <code>batch_production</code>, <code>chat_history</code>.</p>
          </div>
          <div class="flex flex-wrap gap-2 text-xs">
            <button onclick="setQuery('SELECT * FROM seed_bookings ORDER BY id DESC;')" class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded-lg text-cyan-300 border border-slate-700">Bookings</button>
            <button onclick="setQuery('SELECT * FROM users;')" class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded-lg text-blue-300 border border-slate-700">Users</button>
            <button onclick="setQuery('SELECT district, count(*) as count, sum(quantity_lakhs) as total_lakhs, sum(estimated_price_inr) as revenue FROM seed_bookings GROUP BY district;')" class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded-lg text-amber-300 border border-slate-700">By District</button>
            <button onclick="setQuery('SELECT * FROM water_logs ORDER BY id DESC LIMIT 10;')" class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded-lg text-rose-300 border border-slate-700">Water Logs</button>
            <button onclick="setQuery('SELECT * FROM chat_history ORDER BY id DESC LIMIT 10;')" class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded-lg text-purple-300 border border-slate-700">Chat History</button>
          </div>
        </div>

        <div class="flex gap-2">
          <input id="sql-input" type="text" value="SELECT * FROM seed_bookings ORDER BY id DESC;" class="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-4 py-2.5 font-mono text-xs focus:outline-none focus:border-amber-500 text-amber-300">
          <button onclick="runSQL()" class="bg-amber-600 hover:bg-amber-500 text-white px-5 py-2.5 rounded-xl text-xs font-bold flex items-center gap-2 transition shadow-lg shadow-amber-600/30">
            <i class="fa-solid fa-play"></i> Run SQL
          </button>
        </div>

        <div id="sql-result-container" class="mt-4">
          <div class="overflow-x-auto border border-slate-800 rounded-xl">
            <table class="w-full text-left text-xs">
              <thead id="sql-thead" class="bg-slate-950 text-slate-400 font-mono"></thead>
              <tbody id="sql-tbody" class="divide-y divide-slate-800 font-mono">
                <tr><td class="p-4 text-center text-slate-500">Run a SQL query above to view relational records.</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <!-- 3. USERS & FARMERS TAB (ADMIN ONLY) -->
    <div id="tab-users" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6 border border-slate-800 space-y-6">
        <div class="flex items-center justify-between">
          <div>
            <h2 class="text-lg font-bold text-white flex items-center gap-2">
              <i class="fa-solid fa-users text-blue-400"></i> User & Farmer Account Management
            </h2>
            <p class="text-xs text-slate-400">Manage registered aquaculture farmers, staff, and administrators.</p>
          </div>
          <button onclick="openCreateUserModal()" class="bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition">
            <i class="fa-solid fa-user-plus"></i> Add User / Admin
          </button>
        </div>

        <div class="overflow-x-auto border border-slate-800 rounded-xl">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-950 text-slate-400 uppercase">
              <tr>
                <th class="p-3.5">ID</th>
                <th class="p-3.5">Username</th>
                <th class="p-3.5">Full Name</th>
                <th class="p-3.5">Role</th>
                <th class="p-3.5">Phone</th>
                <th class="p-3.5">Farm District</th>
                <th class="p-3.5">Registered At</th>
              </tr>
            </thead>
            <tbody id="users-tbody" class="divide-y divide-slate-800 font-medium">
              <tr><td colspan="7" class="p-4 text-center text-slate-500">Loading users...</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- 4. SEED BOOKINGS TAB -->
    <div id="tab-bookings" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6 border border-slate-800 space-y-6">
        <div class="flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
          <div>
            <h2 class="text-lg font-bold text-white flex items-center gap-2">
              <i class="fa-solid fa-clipboard-list text-emerald-400"></i> <span id="bookings-panel-title">Seed Bookings Portal</span>
            </h2>
            <p class="text-xs text-slate-400">SPF Litopenaeus vannamei and Black Tiger post-larvae bookings for coastal AP farms.</p>
          </div>
          <div class="flex gap-2">
            <button onclick="loadBookings()" class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 rounded-lg text-cyan-300 text-xs font-semibold border border-slate-700">
              <i class="fa-solid fa-rotate"></i> Refresh Records
            </button>
          </div>
        </div>

        <!-- Place Booking Form -->
        <div class="p-5 rounded-2xl bg-slate-900/80 border border-slate-800">
          <h3 class="text-sm font-bold text-white mb-3 flex items-center gap-2">
            <i class="fa-solid fa-cart-plus text-emerald-400"></i> Place New Seed Booking
          </h3>
          <form onsubmit="handleBookingSubmit(event)" class="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-4">
            <div>
              <label class="text-xs text-slate-400 block mb-1">Farmer Name</label>
              <input id="book-name" required placeholder="e.g. K. Venkata Rao" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">Phone Number</label>
              <input id="book-phone" required placeholder="10-digit mobile" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">AP Farm District</label>
              <select id="book-district" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
                <option value="Konaseema">Konaseema</option>
                <option value="East Godavari">East Godavari</option>
                <option value="West Godavari">West Godavari</option>
                <option value="Krishna">Krishna</option>
                <option value="Bapatla">Bapatla</option>
                <option value="Nellore">Nellore</option>
                <option value="Prakasam">Prakasam</option>
              </select>
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">Species</label>
              <select id="book-species" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
                <option value="Litopenaeus vannamei">L. vannamei (Whiteleg)</option>
                <option value="Penaeus monodon">P. monodon (Black Tiger)</option>
              </select>
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">Commercial Seed Stage</label>
              <select id="book-stage" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
                <option value="PL10">PL10</option>
                <option value="PL12" selected>PL12</option>
                <option value="PL15">PL15</option>
              </select>
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">Quantity (in Lakhs)</label>
              <input id="book-quantity" type="number" step="0.5" value="3.0" min="0.5" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">Preferred Delivery Date</label>
              <input id="book-date" type="date" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
            </div>
            <div>
              <label class="text-xs text-slate-400 block mb-1">Requested Discount (%)</label>
              <input id="book-discount" type="number" step="1" min="0" max="30" value="0" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
            </div>
            <div class="md:col-span-2 flex items-center gap-2 pt-2">
              <input id="book-hitl" type="checkbox" checked class="w-4 h-4 accent-amber-500">
              <label for="book-hitl" class="text-xs text-amber-300 font-semibold">Route through Day 7 Owner Approval Gate (<code>interrupt()</code> before saving)</label>
            </div>
            <div class="flex items-end">
              <button type="submit" class="w-full bg-emerald-600 hover:bg-emerald-500 text-white py-2.5 rounded-xl text-xs font-bold transition flex items-center justify-center gap-2 shadow-lg shadow-emerald-600/30">
                <i class="fa-solid fa-save"></i> Submit Booking
              </button>
            </div>
          </form>
        </div>

        <!-- Bookings Table -->
        <div class="overflow-x-auto border border-slate-800 rounded-xl">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-950 text-slate-400 uppercase">
              <tr>
                <th class="p-3.5">ID</th>
                <th class="p-3.5">Booking ID</th>
                <th class="p-3.5">Farmer</th>
                <th class="p-3.5">Phone</th>
                <th class="p-3.5">District</th>
                <th class="p-3.5">Species</th>
                <th class="p-3.5">Stage</th>
                <th class="p-3.5">Quantity</th>
                <th class="p-3.5">Price (Est.)</th>
                <th class="p-3.5">Delivery</th>
                <th class="p-3.5">PCR Status</th>
                <th class="p-3.5">Shipment Status</th>
                <th class="p-3.5">Actions</th>
              </tr>
            </thead>
            <tbody id="bookings-tbody" class="divide-y divide-slate-800">
              <tr><td colspan="13" class="p-4 text-center text-slate-500">Loading bookings...</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- 5. WATER QUALITY TAB -->
    <div id="tab-water" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6 border border-slate-800 space-y-6">
        <h2 class="text-lg font-bold text-white flex items-center gap-2">
          <i class="fa-solid fa-droplet text-cyan-400"></i> Water Quality Validator & SQLite Logger
        </h2>
        <div class="grid grid-cols-1 md:grid-cols-6 gap-4">
          <div>
            <label class="text-xs text-slate-400 block mb-1">Tank Identifier</label>
            <input id="wq-tank" type="text" value="LRT-Tank-01" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs font-mono text-cyan-300">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Temperature (°C) [28-30]</label>
            <input id="wq-temp" type="number" step="0.1" value="28.5" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Salinity (ppt) [28-35]</label>
            <input id="wq-sal" type="number" step="0.5" value="32.0" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">pH [7.8-8.3]</label>
            <input id="wq-ph" type="number" step="0.1" value="8.1" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">DO (mg/L) [>5.0]</label>
            <input id="wq-do" type="number" step="0.1" value="6.2" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Ammonia (mg/L) [&lt;0.1]</label>
            <input id="wq-ammonia" type="number" step="0.01" value="0.04" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
          </div>
        </div>

        <div class="flex gap-3">
          <button onclick="evaluateWater()" class="bg-cyan-600 hover:bg-cyan-500 text-white px-5 py-2.5 rounded-xl text-xs font-bold transition flex items-center gap-2 shadow-lg shadow-cyan-600/30">
            <i class="fa-solid fa-check"></i> Evaluate & Log to SQLite
          </button>
          <button onclick="setWaterPreset(26.0, 32.0, 8.0, 4.2, 0.15)" class="bg-slate-800 hover:bg-slate-700 text-slate-300 px-4 py-2 rounded-xl text-xs font-semibold">
            Test Critical Anomaly Preset
          </button>
        </div>

        <div id="wq-result" class="p-4 rounded-xl border border-slate-800 bg-slate-900/50 hidden"></div>

        <div class="mt-6">
          <h3 class="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3">Recent Tank Sensor Logs (Table: <code>water_logs</code>)</h3>
          <div class="overflow-x-auto border border-slate-800 rounded-xl">
            <table class="w-full text-left text-xs">
              <thead class="bg-slate-950 text-slate-400 uppercase">
                <tr>
                  <th class="p-3">ID</th>
                  <th class="p-3">Tank</th>
                  <th class="p-3">Temp</th>
                  <th class="p-3">Salinity</th>
                  <th class="p-3">pH</th>
                  <th class="p-3">DO</th>
                  <th class="p-3">Ammonia</th>
                  <th class="p-3">Status</th>
                  <th class="p-3">Logged At</th>
                </tr>
              </thead>
              <tbody id="water-logs-tbody" class="divide-y divide-slate-800 font-mono">
                <tr><td colspan="9" class="p-4 text-center text-slate-500">Loading water logs...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <!-- 6. PRODUCTION CALCULATOR TAB -->
    <div id="tab-calculator" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6 border border-slate-800 space-y-6">
        <h2 class="text-lg font-bold text-white flex items-center gap-2">
          <i class="fa-solid fa-calculator text-indigo-400"></i> Shrimp Seed Production Math Calculator
        </h2>
        <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label class="text-xs text-slate-400 block mb-1">Number of Larval Tanks</label>
            <input id="calc-tanks" type="number" value="10" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Water Capacity per Tank (Liters)</label>
            <input id="calc-vol" type="number" value="20000" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Stocking Density (Nauplii/Liter)</label>
            <input id="calc-density" type="number" value="100" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Expected Survival Rate (%)</label>
            <input id="calc-survival" type="number" value="60" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
          </div>
        </div>
        <button onclick="calculateYield()" class="bg-indigo-600 hover:bg-indigo-500 text-white px-5 py-2.5 rounded-xl text-xs font-bold transition flex items-center gap-2 shadow-lg shadow-indigo-600/30">
          <i class="fa-solid fa-calculator"></i> Calculate & Save Batch to SQLite
        </button>

        <div id="calc-result" class="grid grid-cols-1 md:grid-cols-3 gap-4 hidden">
          <div class="p-5 bg-slate-900/80 rounded-2xl border border-slate-800 text-center">
            <p class="text-xs text-slate-400">Total Water Volume</p>
            <p id="res-volume" class="text-2xl font-bold text-cyan-400 mt-1">200,000 L</p>
          </div>
          <div class="p-5 bg-slate-900/80 rounded-2xl border border-slate-800 text-center">
            <p class="text-xs text-slate-400">Total Nauplii Stocked</p>
            <p id="res-nauplii" class="text-2xl font-bold text-amber-400 mt-1">20.00 M</p>
          </div>
          <div class="p-5 bg-slate-900/80 rounded-2xl border border-slate-800 text-center">
            <p class="text-xs text-slate-400">Estimated Harvest (PL10-PL15)</p>
            <p id="res-pl" class="text-2xl font-bold text-emerald-400 mt-1">12.00 M PL</p>
          </div>
        </div>

        <div class="mt-4">
          <h3 class="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3">Saved Batch Yield Calculations (Table: <code>batch_production</code>)</h3>
          <div class="overflow-x-auto border border-slate-800 rounded-xl">
            <table class="w-full text-left text-xs">
              <thead class="bg-slate-950 text-slate-400 uppercase">
                <tr>
                  <th class="p-3">Batch Code</th>
                  <th class="p-3">Tanks</th>
                  <th class="p-3">Total Water</th>
                  <th class="p-3">Nauplii Stocked</th>
                  <th class="p-3">Survival %</th>
                  <th class="p-3">Est. PL Output</th>
                </tr>
              </thead>
              <tbody id="batch-history-tbody" class="divide-y divide-slate-800 font-mono">
                <tr><td colspan="6" class="p-4 text-center text-slate-500">Calculate a batch above to persist to SQLite.</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <!-- 7. SOPS & BIOSECURITY TAB -->
    <div id="tab-sops" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6 border border-slate-800 space-y-6">
        <div class="flex flex-col md:flex-row items-center justify-between gap-4">
          <div>
            <h2 class="text-lg font-bold text-white flex items-center gap-2">
              <i class="fa-solid fa-book-medical text-rose-400"></i> Hatchery Standard Operating Procedures & Biosecurity Library
            </h2>
            <p class="text-xs text-slate-400">16 official protocols covering water treatment, larval stages, WSSV/EHP PCR testing, and CAA guidelines.</p>
          </div>
          <input oninput="searchSOPs(this.value)" placeholder="Search SOPs, diseases, PCR, stress tests..." class="bg-slate-950 border border-slate-700 rounded-xl px-4 py-2 text-xs w-full md:w-80 text-white">
        </div>
        <div id="sops-container" class="grid grid-cols-1 md:grid-cols-2 gap-4"></div>
      </div>
    </div>

    <!-- 8. REGRESSION SUITE TAB -->
    <div id="tab-tests" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6 border border-slate-800 space-y-6">
        <div class="flex items-center justify-between">
          <div>
            <h2 class="text-lg font-bold text-white flex items-center gap-2">
              <i class="fa-solid fa-vial-circle-check text-purple-400"></i> Automated Hatchery Regression Test Suite
            </h2>
            <p class="text-xs text-slate-400">Validates biological criteria, feeding transitions, math, and Indian regulatory compliance.</p>
          </div>
          <button onclick="runSuite()" class="bg-purple-600 hover:bg-purple-500 text-white px-4 py-2 rounded-xl text-xs font-bold transition shadow-lg shadow-purple-600/30">
            Execute All Tests
          </button>
        </div>
        <div id="test-metrics" class="hidden p-4 bg-slate-900/80 rounded-xl border border-slate-800 flex items-center gap-6 text-xs">
          <div>Total Tests: <b id="test-total" class="text-white">6</b></div>
          <div>Passed: <b id="test-passed" class="text-emerald-400">6</b></div>
          <div>Accuracy: <b id="test-acc" class="text-cyan-400">100%</b></div>
        </div>
        <div id="tests-list" class="space-y-3">
          <p class="text-xs text-slate-500">Click 'Execute All Tests' to run the evaluation suite live.</p>
        </div>
      </div>
    </div>

  </main>

  <!-- LOGIN / REGISTER MODAL -->
  <div id="auth-modal" class="fixed inset-0 modal-backdrop flex items-center justify-center p-4 z-50 hidden">
    <div class="glass rounded-3xl max-w-md w-full p-6 sm:p-8 border border-slate-700 shadow-2xl space-y-5">
      <div class="flex items-center justify-between border-b border-slate-800 pb-4">
        <div class="flex items-center gap-2.5">
          <span class="text-2xl">🦐</span>
          <h3 class="font-extrabold text-white text-lg">Account Login</h3>
        </div>
        <button onclick="closeLoginModal()" class="text-slate-400 hover:text-white"><i class="fa-solid fa-xmark text-lg"></i></button>
      </div>

      <!-- Quick 1-Click Demo Login Buttons -->
      <div class="space-y-2">
        <p class="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Fast 1-Click Login (Full Access vs User)</p>
        <div class="grid grid-cols-2 gap-2">
          <button onclick="quickLogin('eswar', 'admin123')" class="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 hover:bg-amber-500/20 text-left transition">
            <p class="font-bold text-amber-300 text-xs flex items-center gap-1.5"><i class="fa-solid fa-crown text-[10px]"></i> Eswar (Admin)</p>
            <p class="text-[10px] text-amber-400/80 mt-0.5">Full System Access</p>
          </button>
          <button onclick="quickLogin('farmer', 'farmer123')" class="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 hover:bg-emerald-500/20 text-left transition">
            <p class="font-bold text-emerald-300 text-xs flex items-center gap-1.5"><i class="fa-solid fa-user text-[10px]"></i> Farmer User</p>
            <p class="text-[10px] text-emerald-400/80 mt-0.5">Order & Track Seed</p>
          </button>
        </div>
      </div>

      <div class="relative flex items-center justify-center">
        <div class="border-t border-slate-800 w-full"></div>
        <span class="bg-[#0b1329] px-3 text-[11px] text-slate-500 uppercase font-bold absolute">Or Enter Credentials</span>
      </div>

      <!-- Standard Login Form -->
      <form onsubmit="handleLogin(event)" class="space-y-3.5">
        <div>
          <label class="text-xs text-slate-400 block mb-1">Username</label>
          <input id="login-username" required placeholder="admin, eswar, or farmer" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
        </div>
        <div>
          <label class="text-xs text-slate-400 block mb-1">Password</label>
          <input id="login-password" type="password" required placeholder="••••••••" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
        </div>
        <button type="submit" class="w-full bg-cyan-600 hover:bg-cyan-500 text-white py-2.5 rounded-xl text-xs font-bold transition shadow-lg shadow-cyan-600/30">
          Sign In
        </button>
      </form>
    </div>
  </div>

  <!-- ADD USER MODAL (ADMIN ONLY) -->
  <div id="create-user-modal" class="fixed inset-0 modal-backdrop flex items-center justify-center p-4 z-50 hidden">
    <div class="glass rounded-3xl max-w-md w-full p-6 sm:p-8 border border-slate-700 shadow-2xl space-y-4">
      <div class="flex items-center justify-between border-b border-slate-800 pb-3">
        <h3 class="font-extrabold text-white text-base flex items-center gap-2">
          <i class="fa-solid fa-user-plus text-blue-400"></i> Register New User / Farmer
        </h3>
        <button onclick="closeCreateUserModal()" class="text-slate-400 hover:text-white"><i class="fa-solid fa-xmark"></i></button>
      </div>
      <form onsubmit="handleCreateUser(event)" class="space-y-3">
        <div>
          <label class="text-xs text-slate-400 block mb-1">Full Name</label>
          <input id="new-fullname" required placeholder="e.g. S. Appa Rao" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
        </div>
        <div>
          <label class="text-xs text-slate-400 block mb-1">Username</label>
          <input id="new-username" required placeholder="unique_username" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
        </div>
        <div>
          <label class="text-xs text-slate-400 block mb-1">Password</label>
          <input id="new-password" type="password" required placeholder="••••••••" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="text-xs text-slate-400 block mb-1">Role</label>
            <select id="new-role" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
              <option value="user">Farmer (User)</option>
              <option value="admin">Administrator (Full Access)</option>
            </select>
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">District</label>
            <select id="new-district" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
              <option value="Konaseema">Konaseema</option>
              <option value="East Godavari">East Godavari</option>
              <option value="West Godavari">West Godavari</option>
              <option value="Krishna">Krishna</option>
              <option value="Bapatla">Bapatla</option>
              <option value="Nellore">Nellore</option>
              <option value="Prakasam">Prakasam</option>
            </select>
          </div>
        </div>
        <div>
          <label class="text-xs text-slate-400 block mb-1">Phone</label>
          <input id="new-phone" placeholder="10-digit mobile" class="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-xs text-white">
        </div>
        <button type="submit" class="w-full mt-2 bg-blue-600 hover:bg-blue-500 text-white py-2.5 rounded-xl text-xs font-bold transition shadow-lg shadow-blue-600/30">
          Save Account to SQLite
        </button>
      </form>
    </div>
  </div>

  <script>
    // State management: Default to Admin Eswar with FULL ACCESS!
    let currentUser = {
      username: 'eswar',
      full_name: 'Eswar (Super Admin)',
      role: 'admin',
      district: 'Konaseema'
    };

    // Initialize UI on load
    window.addEventListener('DOMContentLoaded', () => {
      const savedUser = localStorage.getItem('hatchery_user');
      if (savedUser) {
        try { currentUser = JSON.parse(savedUser); } catch(e){}
      }
      applyUserRoleUI();
      document.getElementById('book-date').value = new Date().toISOString().split('T')[0];
    });

    function applyUserRoleUI() {
      const isAdmin = currentUser.role === 'admin';

      // Update header info
      document.getElementById('user-display-name').innerText = currentUser.full_name;
      document.getElementById('user-display-role').innerText = isAdmin ? 'Super Admin • Full Access' : 'Aqua Farmer • User Portal';
      document.getElementById('side-user-name').innerText = currentUser.full_name;
      document.getElementById('user-avatar').innerText = currentUser.full_name.charAt(0);

      const pill = document.getElementById('role-pill');
      const pillText = document.getElementById('role-pill-text');
      const sideBadge = document.getElementById('side-role-badge');
      const roleBanner = document.getElementById('role-banner');

      if (isAdmin) {
        pill.className = 'text-[10px] font-bold px-2.5 py-0.5 rounded-full gold-badge flex items-center gap-1';
        pillText.innerText = 'Admin: Full Access';
        sideBadge.className = 'mt-1 inline-block text-[10px] font-bold px-2 py-0.5 rounded gold-badge';
        sideBadge.innerText = 'Administrator (Full Access)';
        roleBanner.innerHTML = `
          <div class="flex items-center gap-2">
            <i class="fa-solid fa-crown text-amber-400"></i>
            <span>Logged in as <b>Full Access Administrator (${currentUser.full_name})</b>. Full control: SQLite Studio, Status Controls, User Management.</span>
          </div>
          <span class="text-[11px] text-amber-400/80">Permission Level: <b>Root / SuperAdmin</b></span>
        `;
        roleBanner.classList.remove('hidden');
        document.querySelectorAll('.admin-only').forEach(el => el.classList.remove('hidden'));
        document.getElementById('tab-bookings-label').innerText = 'Seed Bookings Manager';
        document.getElementById('bookings-panel-title').innerText = 'All Farm Seed Bookings (Admin Control)';
      } else {
        pill.className = 'text-[10px] font-bold px-2.5 py-0.5 rounded-full emerald-badge flex items-center gap-1';
        pillText.innerText = 'Farmer User Portal';
        sideBadge.className = 'mt-1 inline-block text-[10px] font-bold px-2 py-0.5 rounded emerald-badge';
        sideBadge.innerText = 'Aqua Farmer';
        roleBanner.innerHTML = `
          <div class="flex items-center gap-2">
            <i class="fa-solid fa-user-check text-emerald-400"></i>
            <span>Logged in as <b>Farmer (${currentUser.full_name})</b>. Book seeds, track orders, and consult AI.</span>
          </div>
          <span class="text-[11px] text-emerald-400/80">Farm District: <b>${currentUser.district || 'Konaseema'}</b></span>
        `;
        document.querySelectorAll('.admin-only').forEach(el => el.classList.add('hidden'));
        document.getElementById('tab-bookings-label').innerText = 'My Seed Orders';
        document.getElementById('bookings-panel-title').innerText = 'My Farm Seed Orders & Status';
      }

      loadDBStats();
      loadBookings();
      loadApprovals();
      loadChatHistory();
      const hitlChk = document.getElementById('book-hitl');
      if (hitlChk) {
        hitlChk.checked = true;
        hitlChk.disabled = !isAdmin;
      }
    }

    // Modal controls
    function openLoginModal() { document.getElementById('auth-modal').classList.remove('hidden'); }
    function closeLoginModal() { document.getElementById('auth-modal').classList.add('hidden'); }
    function openCreateUserModal() { document.getElementById('create-user-modal').classList.remove('hidden'); }
    function closeCreateUserModal() { document.getElementById('create-user-modal').classList.add('hidden'); }

    // Fast 1-Click Login
    async function quickLogin(user, pwd) {
      document.getElementById('login-username').value = user;
      document.getElementById('login-password').value = pwd;
      await handleLogin(new Event('submit'));
    }

    async function handleLogin(e) {
      if (e && e.preventDefault) e.preventDefault();
      const u = document.getElementById('login-username').value.trim();
      const p = document.getElementById('login-password').value.trim();

      try {
        const res = await fetch('/api/auth/login', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ username: u, password: p })
        });
        const data = await res.json();
        if (data.success) {
          currentUser = data.user;
          localStorage.setItem('hatchery_user', JSON.stringify(currentUser));
          closeLoginModal();
          applyUserRoleUI();
          alert(`Welcome, ${currentUser.full_name}! Logged in as ${currentUser.role.toUpperCase()}.`);
        } else {
          alert('Login failed: ' + data.error);
        }
      } catch(err) {
        alert('Server connection error: ' + err);
      }
    }

    function logout() {
      if (confirm('Log out from session?')) {
        currentUser = { username: 'farmer', full_name: 'K. Venkata Rao', role: 'user', district: 'Konaseema' };
        localStorage.removeItem('hatchery_user');
        applyUserRoleUI();
        setTab('chat');
      }
    }

    async function handleCreateUser(e) {
      e.preventDefault();
      const payload = {
        full_name: document.getElementById('new-fullname').value,
        username: document.getElementById('new-username').value,
        password: document.getElementById('new-password').value,
        role: document.getElementById('new-role').value,
        district: document.getElementById('new-district').value,
        phone: document.getElementById('new-phone').value
      };
      const res = await fetch('/api/auth/register', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (data.success) {
        alert('User account created in SQLite for: ' + payload.full_name);
        closeCreateUserModal();
        loadUsers();
      } else {
        alert('Registration failed: ' + data.error);
      }
    }

    async function loadUsers() {
      const res = await fetch('/api/users');
      const users = await res.json();
      const tbody = document.getElementById('users-tbody');
      tbody.innerHTML = users.map(u => `
        <tr class="hover:bg-slate-900/60 font-mono">
          <td class="p-3 text-slate-500">#${u.id}</td>
          <td class="p-3 font-bold text-cyan-300">${u.username}</td>
          <td class="p-3 font-sans font-medium text-white">${u.full_name}</td>
          <td class="p-3">
            <span class="px-2 py-0.5 rounded text-[10px] font-bold ${u.role === 'admin' ? 'gold-badge' : 'emerald-badge'}">
              ${u.role.toUpperCase()}
            </span>
          </td>
          <td class="p-3 text-slate-300">${u.phone || '-'}</td>
          <td class="p-3 font-sans text-slate-300">${u.district}</td>
          <td class="p-3 text-slate-500">${u.created_at}</td>
        </tr>
      `).join('');
    }

    // Tab Switching
    function setTab(tabId) {
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.add('hidden'));
      document.querySelectorAll('.tab-btn').forEach(b => {
        b.classList.remove('tab-active');
        b.classList.add('text-slate-400');
      });
      document.getElementById('tab-' + tabId).classList.remove('hidden');
      const activeBtn = document.getElementById('tab-btn-' + tabId);
      if (activeBtn) {
        activeBtn.classList.add('tab-active');
        activeBtn.classList.remove('text-slate-400');
      }

      if (tabId === 'database') { loadDBStats(); runSQL(); }
      if (tabId === 'users') loadUsers();
      if (tabId === 'bookings') loadBookings();
      if (tabId === 'approvals') loadApprovals();
      if (tabId === 'water') loadWaterLogs();
      if (tabId === 'calculator') loadBatchHistory();
      if (tabId === 'sops') loadSOPs();
    }

    // Database Stats
    async function loadDBStats() {
      try {
        const res = await fetch('/api/db/stats');
        const data = await res.json();
        document.getElementById('kpi-bookings').innerText = data.total_bookings;
        document.getElementById('kpi-lakhs').innerText = data.total_lakhs + ' L';
        document.getElementById('kpi-revenue').innerText = '₹' + data.total_revenue_inr.toLocaleString();
        document.getElementById('kpi-users').innerText = data.total_users;
        document.getElementById('kpi-size').innerText = data.db_size_kb + ' KB';
        document.getElementById('hdr-db-size').innerText = data.db_size_kb + ' KB';
      } catch(e){}
    }

    // SQL Runner
    function setQuery(sql) {
      document.getElementById('sql-input').value = sql;
      runSQL();
    }

    async function runSQL() {
      const sql = document.getElementById('sql-input').value.trim();
      if (!sql) return;

      const res = await fetch('/api/db/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: sql })
      });
      const data = await res.json();
      const thead = document.getElementById('sql-thead');
      const tbody = document.getElementById('sql-tbody');

      if (data.error) {
        thead.innerHTML = '<tr><th class="p-3 text-rose-400">Error</th></tr>';
        tbody.innerHTML = `<tr><td class="p-3 text-rose-300 font-mono">${data.error}</td></tr>`;
        return;
      }

      if (!data.columns || !data.columns.length) {
        thead.innerHTML = '<tr><th class="p-3">Result</th></tr>';
        tbody.innerHTML = '<tr><td class="p-3 text-slate-500">Query executed successfully (0 rows returned).</td></tr>';
        return;
      }

      thead.innerHTML = '<tr>' + data.columns.map(c => `<th class="p-3 uppercase text-slate-400">${c}</th>`).join('') + '</tr>';
      tbody.innerHTML = data.rows.map(r => `
        <tr class="hover:bg-slate-900/60 font-mono">
          ${r.map(cell => `<td class="p-3 text-slate-200">${cell !== null ? cell : '<i class="text-slate-600">null</i>'}</td>`).join('')}
        </tr>
      `).join('');
      loadDBStats();
    }

    // Multi-Agent Chat
    async function handleChatSubmit(e) {
      e.preventDefault();
      const input = document.getElementById('chat-input');
      const text = input.value.trim();
      if (!text) return;
      input.value = '';

      appendChatMessage(currentUser.full_name, text, 'user');

      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: text, username: currentUser.username })
        });
        const data = await res.json();
        appendChatMessage(data.department || 'Assistant', data.reply, 'assistant', data.intent, data.source);
        if (data.checkpoint) {
          loadApprovals();
        }
        loadDBStats();
      } catch (err) {
        appendChatMessage('System', 'Error communicating with server: ' + err, 'error');
      }
    }

    async function loadChatHistory() {
      try {
        const res = await fetch('/api/chat-history?session_id=user_' + encodeURIComponent(currentUser.username));
        const rows = await res.json();
        const box = document.getElementById('chat-messages');
        // Keep the initial welcome card and append saved turns
        while (box.children.length > 1) box.removeChild(box.lastChild);
        rows.forEach(r => {
          appendChatMessage(r.role === 'user' ? currentUser.full_name : (r.department || 'Assistant'), r.message, r.role, r.intent);
        });
      } catch (e) {}
    }

    function sendQuickPrompt(promptText) {
      document.getElementById('chat-input').value = promptText;
      handleChatSubmit({ preventDefault: () => {} });
    }

    function appendChatMessage(sender, text, role, intent, source) {
      const box = document.getElementById('chat-messages');
      const div = document.createElement('div');
      div.className = 'flex gap-3 ' + (role === 'user' ? 'justify-end' : '');
      const safeText = String(text || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
      const formatted = safeText
        .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
        .replace(/`([^`]+)`/g, '<code class="px-1 py-0.5 rounded bg-slate-900 text-cyan-300 font-mono text-[11px]">$1</code>')
        .replace(/\n/g, '<br>');
      const badge = intent ? `<span class="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 ml-2 font-mono">${intent}</span>` : '';
      const srcBadge = source ? `<span class="text-[10px] font-mono px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 ml-1.5"><i class="fa-solid fa-globe text-[9px]"></i> ${source}</span>` : '';

      div.innerHTML = role === 'user'
        ? `<div class="bg-gradient-to-r from-cyan-700 to-blue-700 text-white p-3.5 rounded-2xl rounded-tr-none max-w-xl text-xs sm:text-sm border border-cyan-500/30 shadow-md leading-relaxed">${formatted}</div>`
        : `<div class="w-8 h-8 rounded-xl bg-cyan-600 flex items-center justify-center shrink-0 text-sm shadow-md">🦐</div>
           <div class="bg-slate-800/80 p-4 rounded-2xl rounded-tl-none max-w-2xl text-xs sm:text-sm border border-slate-700/60 shadow-lg">
             <p class="font-bold text-cyan-300 text-xs mb-1.5 flex items-center flex-wrap gap-1">${sender} ${badge} ${srcBadge}</p>
             <div class="text-slate-200 leading-relaxed">${formatted}</div>
           </div>`;

      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
    }

    // Water Quality Check
    async function evaluateWater() {
      const payload = {
        tank_id: document.getElementById('wq-tank').value || 'LRT-Tank-01',
        temperature: parseFloat(document.getElementById('wq-temp').value),
        salinity: parseFloat(document.getElementById('wq-sal').value),
        ph: parseFloat(document.getElementById('wq-ph').value),
        do: parseFloat(document.getElementById('wq-do').value),
        ammonia: parseFloat(document.getElementById('wq-ammonia').value)
      };

      const res = await fetch('/api/water-check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      const resultBox = document.getElementById('wq-result');
      resultBox.classList.remove('hidden');

      const isOpt = data.optimal;
      resultBox.className = 'p-4 rounded-xl border text-xs sm:text-sm ' + (isOpt ? 'border-emerald-500/40 bg-emerald-950/30 text-emerald-300' : 'border-rose-500/40 bg-rose-950/30 text-rose-300');
      resultBox.innerHTML = `<b>${isOpt ? '✓ OPTIMAL STATUS' : '⚠️ ANOMALY DETECTED'} (Saved in SQLite water_logs table)</b><pre class="mt-2 font-sans whitespace-pre-wrap">${data.diagnosis}</pre>`;
      loadWaterLogs();
      loadDBStats();
    }

    function setWaterPreset(t, s, p, d, a) {
      document.getElementById('wq-temp').value = t;
      document.getElementById('wq-sal').value = s;
      document.getElementById('wq-ph').value = p;
      document.getElementById('wq-do').value = d;
      document.getElementById('wq-ammonia').value = a;
      evaluateWater();
    }

    async function loadWaterLogs() {
      const res = await fetch('/api/water-logs');
      const data = await res.json();
      const tbody = document.getElementById('water-logs-tbody');
      tbody.innerHTML = '';
      if (!data.length) {
        tbody.innerHTML = '<tr><td colspan="9" class="p-4 text-center text-slate-500">No logs found in SQLite.</td></tr>';
        return;
      }
      data.forEach(w => {
        const isOpt = w.status === 'OPTIMAL';
        tbody.innerHTML += `
          <tr class="hover:bg-slate-900/60 font-mono">
            <td class="p-3 text-slate-400">#${w.id}</td>
            <td class="p-3 font-bold text-cyan-300">${w.tank_id}</td>
            <td class="p-3">${w.temperature}°C</td>
            <td class="p-3">${w.salinity} ppt</td>
            <td class="p-3">${w.ph}</td>
            <td class="p-3 ${w.dissolved_oxygen < 5 ? 'text-rose-400 font-bold' : ''}">${w.dissolved_oxygen} mg/L</td>
            <td class="p-3 ${w.ammonia > 0.1 ? 'text-rose-400 font-bold' : ''}">${w.ammonia} mg/L</td>
            <td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold ${isOpt ? 'bg-emerald-500/20 text-emerald-400' : 'bg-rose-500/20 text-rose-400'}">${w.status}</span></td>
            <td class="p-3 text-slate-400">${w.logged_at}</td>
          </tr>
        `;
      });
    }

    // Production Math
    async function calculateYield() {
      const payload = {
        tanks: parseInt(document.getElementById('calc-tanks').value),
        volume: parseFloat(document.getElementById('calc-vol').value),
        density: parseFloat(document.getElementById('calc-density').value),
        survival: parseFloat(document.getElementById('calc-survival').value)
      };

      const res = await fetch('/api/calculate-yield', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      document.getElementById('calc-result').classList.remove('hidden');
      document.getElementById('res-volume').innerText = data.total_volume_liters.toLocaleString() + ' L';
      document.getElementById('res-nauplii').innerText = data.total_nauplii_millions + ' M';
      document.getElementById('res-pl').innerText = data.estimated_pl_millions + ' M PL';
      loadBatchHistory();
      loadDBStats();
    }

    async function loadBatchHistory() {
      try {
        const res = await fetch('/api/batch-history');
        const rows = await res.json();
        const tbody = document.getElementById('batch-history-tbody');
        if (!tbody) return;
        if (!rows.length) {
          tbody.innerHTML = '<tr><td colspan="6" class="p-4 text-center text-slate-500">Calculate a batch above to persist to SQLite.</td></tr>';
          return;
        }
        tbody.innerHTML = rows.map(b => `
          <tr class="hover:bg-slate-900/60">
            <td class="p-3 font-bold text-indigo-300">${b.batch_code}</td>
            <td class="p-3">${b.tank_count} x ${(b.tank_volume_liters||0).toLocaleString()} L</td>
            <td class="p-3 text-cyan-300">${(b.total_water_volume_liters||0).toLocaleString()} L</td>
            <td class="p-3 text-amber-300">${((b.initial_nauplii_stocked||0)/1000000).toFixed(2)} M</td>
            <td class="p-3">${b.survival_rate_percent}%</td>
            <td class="p-3 font-bold text-emerald-400">${((b.estimated_pl_production||0)/1000000).toFixed(2)} M PL</td>
          </tr>
        `).join('');
      } catch(e) {}
    }

    // Bookings CRUD & Admin Status Changer
    async function loadBookings() {
      const url = `/api/bookings?username=${currentUser.username}&role=${currentUser.role}`;
      const res = await fetch(url);
      const data = await res.json();
      const tbody = document.getElementById('bookings-tbody');
      tbody.innerHTML = '';
      if (!data.length) {
        tbody.innerHTML = '<tr><td colspan="13" class="p-4 text-center text-slate-500">No bookings found in database.</td></tr>';
        return;
      }

      const isAdmin = currentUser.role === 'admin';

      data.forEach(r => {
        let statusBadge = '';
        if (r.status === 'CONFIRMED') statusBadge = '<span class="px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 font-bold text-[10px]">CONFIRMED</span>';
        else if (r.status === 'PACKED') statusBadge = '<span class="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 font-bold text-[10px]">PACKED IN O2</span>';
        else if (r.status === 'DISPATCHED') statusBadge = '<span class="px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 font-bold text-[10px]">DISPATCHED (IN TRANSIT)</span>';
        else if (r.status === 'DELIVERED') statusBadge = '<span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold text-[10px]">DELIVERED AT FARM</span>';
        else statusBadge = `<span class="px-2 py-0.5 rounded bg-slate-700 text-slate-300 text-[10px] font-bold">${r.status}</span>`;

        let actionControls = '';
        if (isAdmin) {
          actionControls = `
            <div class="flex items-center gap-1.5">
              <select onchange="updateBookingStatus('${r.booking_id}', this.value)" class="bg-slate-900 border border-slate-700 rounded px-1.5 py-1 text-[10px] text-white">
                <option value="CONFIRMED" ${r.status==='CONFIRMED'?'selected':''}>Confirm</option>
                <option value="PACKED" ${r.status==='PACKED'?'selected':''}>Pack O2</option>
                <option value="DISPATCHED" ${r.status==='DISPATCHED'?'selected':''}>Dispatch</option>
                <option value="DELIVERED" ${r.status==='DELIVERED'?'selected':''}>Delivered</option>
              </select>
              <button onclick="deleteBooking(${r.id})" class="text-rose-400 hover:text-rose-300 px-1 py-1" title="Delete from SQLite"><i class="fa-solid fa-trash"></i></button>
            </div>
          `;
        } else {
          actionControls = '<span class="text-slate-500 text-[10px]">Active</span>';
        }

        tbody.innerHTML += `
          <tr class="hover:bg-slate-900/60 font-medium">
            <td class="p-3 text-slate-500 font-mono">#${r.id}</td>
            <td class="p-3 font-mono text-cyan-400 font-bold">${r.booking_id || '-'}</td>
            <td class="p-3 text-white font-semibold">${r.farmer_name}</td>
            <td class="p-3 font-mono text-slate-300">${r.phone}</td>
            <td class="p-3 text-slate-300">${r.district}</td>
            <td class="p-3 text-slate-200">${r.species}</td>
            <td class="p-3"><span class="px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 font-bold">${r.pl_stage}</span></td>
            <td class="p-3 font-bold text-white">${r.quantity_lakhs} L</td>
            <td class="p-3 text-amber-300 font-mono">₹${(r.estimated_price_inr || 0).toLocaleString()}</td>
            <td class="p-3 text-slate-300 font-mono">${r.delivery_date}</td>
            <td class="p-3"><span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold text-[10px]"><i class="fa-solid fa-certificate"></i> ${r.pcr_status}</span></td>
            <td class="p-3">${statusBadge}</td>
            <td class="p-3">${actionControls}</td>
          </tr>
        `;
      });
      loadDBStats();
    }

    async function handleBookingSubmit(e) {
      e.preventDefault();
      const payload = {
        farmer_name: document.getElementById('book-name').value,
        phone: document.getElementById('book-phone').value,
        district: document.getElementById('book-district').value,
        species: document.getElementById('book-species').value,
        pl_stage: document.getElementById('book-stage').value,
        quantity_lakhs: parseFloat(document.getElementById('book-quantity').value),
        discount_percent: parseFloat(document.getElementById('book-discount').value || 0),
        delivery_date: document.getElementById('book-date').value || new Date().toISOString().split('T')[0],
        username: currentUser.username,
        require_approval: document.getElementById('book-hitl').checked
      };
      const res = await fetch('/api/book', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!data.success) {
        alert('Validation error at Sales node: ' + data.error);
        return;
      }
      if (data.interrupted) {
        alert(`Paused at owner_approval (thread: ${data.checkpoint.thread_id}). Nothing is saved until the Hatchery Owner approves in the "Owner Approval (Day 7)" tab!`);
        loadApprovals();
        setTab('approvals');
      } else {
        alert('Seed Booking Confirmed and saved to SQLite for ' + payload.farmer_name + '!');
        loadBookings();
      }
    }

    // =========================================================================
    // DAY 7 HUMAN-IN-THE-LOOP OWNER APPROVAL FUNCTIONS
    // =========================================================================
    function fillApprovalTest(text) {
      document.getElementById('hitl-draft-input').value = text;
    }

    async function submitApprovalDraft(e) {
      e.preventDefault();
      const msg = document.getElementById('hitl-draft-input').value.trim();
      const fb = document.getElementById('hitl-submit-feedback');
      if (!msg) return;

      const res = await fetch('/api/approvals/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: msg, username: currentUser.username })
      });
      const data = await res.json();
      fb.classList.remove('hidden');
      if (data.success) {
        fb.className = 'p-3 rounded-xl text-xs border border-amber-500/40 bg-amber-950/30 text-amber-200';
        fb.innerHTML = `<b>⏸️ Paused at <code>owner_approval</code> (<code>__interrupt__</code>):</b> Thread <code>${data.checkpoint.thread_id}</code> &bull; ${data.checkpoint.summary_line}`;
        document.getElementById('hitl-draft-input').value = '';
        loadApprovals();
      } else {
        fb.className = 'p-3 rounded-xl text-xs border border-rose-500/40 bg-rose-950/30 text-rose-300';
        fb.innerHTML = `<b>⛔ Stopped at <code>sales</code> (Owner NOT interrupted):</b> ${data.error}`;
      }
    }

    async function loadApprovals() {
      try {
        const res = await fetch(`/api/approvals?username=${encodeURIComponent(currentUser.username)}&role=${encodeURIComponent(currentUser.role)}`);
        const items = await res.json();
        const pendingCount = items.filter(x => x.status === 'PENDING').length;
        const badge = document.getElementById('pending-badge');
        if (badge) {
          badge.innerText = pendingCount;
          badge.classList.toggle('hidden', pendingCount === 0);
        }

        const list = document.getElementById('approvals-list');
        if (!list) return;
        if (!items.length) {
          list.innerHTML = '<p class="text-xs text-slate-500 p-4 border border-slate-800 rounded-xl">No approval checkpoints yet. Submit a draft order above or from the Seed Bookings tab.</p>';
          return;
        }

        const isAdmin = currentUser.role === 'admin';
        list.innerHTML = items.map(cp => {
          const isPending = cp.status === 'PENDING';
          const isApproved = cp.status === 'APPROVED';
          const badgeCls = isPending
            ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
            : (isApproved ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40' : 'bg-rose-500/20 text-rose-300 border-rose-500/40');
          const statusLabel = isPending ? '⏸️ PAUSED @ owner_approval' : (isApproved ? '✅ APPROVED → operations' : '❌ DECLINED → decline');
          const o = cp.order || {};

          const adminControls = (isPending && isAdmin) ? `
            <div class="mt-3 pt-3 border-t border-slate-800 flex flex-col sm:flex-row gap-2 items-stretch sm:items-center">
              <input id="note-${cp.thread_id}" type="text" placeholder="Optional owner note (e.g. Approved for morning dispatch)..." class="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white">
              <div class="flex gap-2">
                <button onclick="decideApproval('${cp.thread_id}', 'yes')" class="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs flex items-center gap-1.5 transition">
                  <i class="fa-solid fa-check"></i> Approve (yes)
                </button>
                <button onclick="decideApproval('${cp.thread_id}', 'no')" class="px-4 py-2 rounded-xl bg-rose-700 hover:bg-rose-600 text-white font-bold text-xs flex items-center gap-1.5 transition">
                  <i class="fa-solid fa-xmark"></i> Decline (no)
                </button>
              </div>
            </div>
          ` : (isPending && !isAdmin ? `<p class="mt-2 text-[11px] text-amber-300/80"><i class="fa-solid fa-clock"></i> Waiting for Hatchery Owner (Admin) approval. Switch role to Admin to test approving.</p>` : '');

          const resultNote = cp.reply ? `<div class="mt-2 p-2.5 rounded-xl bg-slate-950 border border-slate-800 text-[11px] text-slate-300"><b>Graph Output:</b> ${cp.reply}</div>` : '';

          return `
            <div class="p-4 rounded-2xl bg-slate-900/80 border border-slate-800 shadow-md">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex items-center gap-2 flex-wrap">
                  <span class="px-2.5 py-0.5 rounded-full border text-[10px] font-bold ${badgeCls}">${statusLabel}</span>
                  <span class="font-mono text-[11px] text-cyan-400">thread: ${cp.thread_id}</span>
                  <span class="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400 font-mono">${cp.source}</span>
                </div>
                <span class="text-[11px] text-slate-500 font-mono">${cp.created_at}</span>
              </div>
              <p class="mt-2 text-sm font-bold text-white">${cp.summary_line}</p>
              <p class="text-[11px] text-slate-400 mt-1">Subtotal: ₹${(o.subtotal_inr||0).toLocaleString()} &bull; Discount: ${o.discount_percent||0}% &bull; Final Total: <b class="text-amber-300">₹${(o.total_inr||0).toLocaleString()}</b>${cp.booking_id ? ` &bull; Saved ID: <b class="text-emerald-400">${cp.booking_id}</b>` : ''}</p>
              ${resultNote}
              ${adminControls}
            </div>
          `;
        }).join('');
      } catch(e) {}
    }

    async function decideApproval(threadId, decision) {
      const noteEl = document.getElementById('note-' + threadId);
      const ownerNote = noteEl ? noteEl.value.trim() : '';
      const res = await fetch('/api/approvals/decide', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          thread_id: threadId,
          decision: decision,
          owner_note: ownerNote,
          decided_by: currentUser.username,
          role: currentUser.role
        })
      });
      const data = await res.json();
      if (!data.success) {
        alert('Error: ' + data.error);
        return;
      }
      loadApprovals();
      loadBookings();
      loadDBStats();
    }

    async function updateBookingStatus(bookingId, newStatus) {
      await fetch('/api/bookings/update-status', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ booking_id: bookingId, status: newStatus })
      });
      loadBookings();
    }

    async function deleteBooking(id) {
      if (!confirm('Are you sure you want to delete booking #' + id + ' from SQLite?')) return;
      await fetch('/api/bookings/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: id })
      });
      loadBookings();
    }

    // SOPs & Biosecurity
    let allSOPs = [];
    async function loadSOPs() {
      const res = await fetch('/api/sops');
      allSOPs = await res.json();
      renderSOPs(allSOPs);
    }

    function renderSOPs(list) {
      const c = document.getElementById('sops-container');
      c.innerHTML = list.map(s => `
        <div class="p-4 bg-slate-900/80 rounded-2xl border border-slate-800 hover:border-slate-700 transition space-y-1.5 shadow-md">
          <div class="flex items-center justify-between text-xs">
            <span class="font-bold text-cyan-400">${s.title}</span>
            <span class="font-mono text-slate-500 text-[10px] bg-slate-950 px-2 py-0.5 rounded">${s.id}</span>
          </div>
          <p class="text-xs text-slate-300 leading-relaxed">${s.doc}</p>
        </div>
      `).join('');
    }

    function searchSOPs(query) {
      const q = query.toLowerCase();
      const filtered = allSOPs.filter(s => s.title.toLowerCase().includes(q) || s.doc.toLowerCase().includes(q));
      renderSOPs(filtered);
    }

    // Regression Suite
    async function runSuite() {
      const list = document.getElementById('tests-list');
      list.innerHTML = '<p class="text-xs text-cyan-400 animate-pulse font-mono">Executing automated regression suite...</p>';
      const res = await fetch('/api/run-tests', { method: 'POST' });
      const data = await res.json();

      document.getElementById('test-metrics').classList.remove('hidden');
      document.getElementById('test-total').innerText = data.total;
      document.getElementById('test-passed').innerText = data.passed;
      document.getElementById('test-acc').innerText = data.accuracy;

      list.innerHTML = data.results.map(r => `
        <div class="p-3.5 bg-slate-900/80 rounded-xl border border-slate-800 flex items-start justify-between text-xs shadow-md">
          <div>
            <div class="flex items-center gap-2 mb-1">
              <span class="font-bold text-white">#${r.id} [${r.category}]</span>
              <span class="px-2 py-0.5 rounded text-[10px] font-bold ${r.status === 'PASS' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-rose-500/20 text-rose-400'}">${r.status}</span>
            </div>
            <p class="text-slate-300 mb-1">Q: ${r.query}</p>
            <p class="text-slate-500 text-[11px]">Matched: "${r.expected}" | ${r.answer_snippet}</p>
          </div>
        </div>
      `).join('');
    }
  </script>
</body>
</html>
"""

def run_server():
    global PORT
    assigned_port = int(os.environ.get("PORT", 5000))
    ports_to_try = [assigned_port, 5000, 8000, 8080, 8888, 9000] if assigned_port != 5000 else [5000, 8000, 8080, 8888, 9000]
    for try_port in ports_to_try:
        try:
            server_address = (HOST, try_port)
            httpd = ThreadedHTTPServer(server_address, HatcheryAppHandler)
            PORT = try_port
            break
        except Exception:
            continue
    else:
        server_address = (HOST, 0)
        httpd = ThreadedHTTPServer(server_address, HatcheryAppHandler)
        PORT = httpd.server_address[1]

    print("=" * 75)
    print(f"🦐 HANUMAN SRI HATCHERIES - ENTERPRISE AI AQUACULTURE PLATFORM")
    print(f"   Open in browser: http://localhost:{PORT}  (bound to {HOST}:{PORT})")
    print(f"   Role-Based Auth & Full Admin Access Enabled")
    print(f"   Database: {database.DB_PATH}")
    print("=" * 75)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
