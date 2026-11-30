#!/usr/bin/env python3
# DriveReady OPC 2026 - Agentic AI in Aquaculture
# Roll Number: 24P31A4281
# Unified Localhost Web Application with SQLite Database
# Domain: Hanuman Sri Hatcharies / Coastal Andhra Pradesh

import os
import sys
import json
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
from datetime import datetime

# Import domain components from daily modules & database
import database
from day2.task2 import SPECIES_CATALOG, WATER_STANDARDS
from day5.task5 import HATCHERY_SOPS
from day6.task6 import graph, check_water_parameters, calculate_batch_math, get_stage_feeding_regime, get_disease_biosecurity_sop

HOST = "127.0.0.1"
PORT = 5000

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
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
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
            self._send_json(database.get_all_bookings())
        elif path == "/api/water-logs":
            self._send_json(database.get_recent_water_logs())
        elif path == "/api/batch-history":
            self._send_json(database.get_recent_batch_calculations())
        elif path == "/api/db/stats":
            self._send_json(database.get_database_stats())
        elif path == "/api/chat-history":
            self._send_json(database.get_chat_history())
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

        if path == "/api/chat":
            message = data.get("message", "").strip()
            if not message:
                self._send_json({"error": "Empty message"}, status=400)
                return

            dept = "Information Desk"
            intent = "general"
            reply = ""
            for update in graph.stream({"message": message, "intent": "", "department": "", "reply": ""}):
                for node_name, node_state in update.items():
                    if node_name == "classify":
                        dept = node_state.get("department", dept)
                        intent = node_state.get("intent", intent)
                    elif node_state.get("reply"):
                        reply = node_state.get("reply")

            # Persist chat turn to SQLite
            database.log_chat_message(role="user", message=message, session_id="web_session")
            database.log_chat_message(role="assistant", message=reply, department=dept, intent=intent, session_id="web_session")

            self._send_json({
                "message": message,
                "intent": intent,
                "department": dept,
                "reply": reply,
                "timestamp": datetime.now().strftime("%H:%M:%S")
            })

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

            # Persist to SQLite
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

        elif path == "/api/book":
            farmer_name = data.get("farmer_name", "").strip()
            phone = data.get("phone", "").strip()
            district = data.get("district", "Konaseema")
            species = data.get("species", "Litopenaeus vannamei")
            pl_stage = data.get("pl_stage", "PL12")
            quantity = float(data.get("quantity_lakhs", 1.0))
            delivery_date = data.get("delivery_date", datetime.now().strftime("%Y-%m-%d"))

            # Save in SQLite
            record = database.add_booking(farmer_name, phone, district, species, pl_stage, quantity, delivery_date)
            self._send_json({"success": True, "record": record})

        elif path == "/api/bookings/delete":
            booking_id = data.get("id")
            success = database.delete_booking(booking_id)
            self._send_json({"success": success})

        elif path == "/api/db/query":
            query = data.get("query", "")
            result = database.execute_custom_sql(query)
            self._send_json(result)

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

            self._send_json({
                "total": len(cases),
                "passed": passed_count,
                "accuracy": f"{(passed_count/len(cases))*100:.1f}%",
                "results": test_results
            })
        else:
            self._send_json({"error": "Unknown POST route"}, status=404)

# ==============================================================================
# EMBEDDED SINGLE PAGE APPLICATION (UI) WITH DATABASE STUDIO
# ==============================================================================
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Hanuman Sri Hatcharies | AI Management System with SQLite Database</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    body { font-family: 'Inter', sans-serif; background-color: #0b1329; color: #e2e8f0; }
    .glass { background: rgba(15, 23, 42, 0.75); backdrop-filter: blur(12px); border: 1px solid rgba(255, 255, 255, 0.08); }
    .tab-active { background: #0284c7; color: #ffffff; border-color: #38bdf8; }
  </style>
</head>
<body class="min-h-screen flex flex-col">

  <!-- Header -->
  <header class="glass sticky top-0 z-50 px-6 py-4 flex flex-wrap items-center justify-between border-b border-slate-800">
    <div class="flex items-center space-x-3">
      <div class="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-500 to-blue-600 flex items-center justify-center text-xl shadow-lg shadow-cyan-500/20">
        🦐
      </div>
      <div>
        <h1 class="text-xl font-bold text-white tracking-tight flex items-center gap-2">
          Hanuman Sri Hatcharies
          <span class="text-xs px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">SQLite DB Connected</span>
        </h1>
        <p class="text-xs text-slate-400">Agentic AI Management System | Coastal Andhra Pradesh | Roll: 24P31A4281</p>
      </div>
    </div>
    <div class="flex items-center gap-4 text-xs">
      <div class="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800">
        <i class="fa-solid fa-database text-cyan-400"></i>
        <span>DB: <b id="hdr-db-size" class="text-slate-200">hatchery.db</b></span>
      </div>
      <div class="flex items-center gap-2 text-slate-400">
        <span class="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse"></span>
        <span>Status: <b class="text-slate-200">Online</b></span>
      </div>
    </div>
  </header>

  <!-- Navigation Tabs -->
  <nav class="bg-slate-900/90 border-b border-slate-800 px-6 flex gap-2 overflow-x-auto py-2">
    <button onclick="setTab('chat')" id="tab-btn-chat" class="tab-btn px-4 py-2 rounded-lg text-sm font-medium transition flex items-center gap-2 tab-active">
      <i class="fa-solid fa-robot"></i> Multi-Agent Chat
    </button>
    <button onclick="setTab('database')" id="tab-btn-database" class="tab-btn px-4 py-2 rounded-lg text-sm font-medium transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-database text-amber-400"></i> SQLite Studio
    </button>
    <button onclick="setTab('bookings')" id="tab-btn-bookings" class="tab-btn px-4 py-2 rounded-lg text-sm font-medium transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-clipboard-list text-emerald-400"></i> Seed Bookings
    </button>
    <button onclick="setTab('water')" id="tab-btn-water" class="tab-btn px-4 py-2 rounded-lg text-sm font-medium transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-droplet text-cyan-400"></i> Water Quality Guard
    </button>
    <button onclick="setTab('calculator')" id="tab-btn-calculator" class="tab-btn px-4 py-2 rounded-lg text-sm font-medium transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-calculator text-indigo-400"></i> Production Math
    </button>
    <button onclick="setTab('sops')" id="tab-btn-sops" class="tab-btn px-4 py-2 rounded-lg text-sm font-medium transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-book-medical text-rose-400"></i> SOPs & Disease Library
    </button>
    <button onclick="setTab('tests')" id="tab-btn-tests" class="tab-btn px-4 py-2 rounded-lg text-sm font-medium transition flex items-center gap-2 text-slate-400 hover:text-white">
      <i class="fa-solid fa-vial-circle-check text-purple-400"></i> Regression Suite
    </button>
  </nav>

  <!-- Main Content Container -->
  <main class="flex-1 max-w-7xl w-full mx-auto p-4 md:p-6">

    <!-- 1. CHAT TAB -->
    <div id="tab-chat" class="tab-panel">
      <div class="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div class="lg:col-span-3 glass rounded-2xl flex flex-col h-[70vh] shadow-xl">
          <div class="p-4 border-b border-slate-800 flex items-center justify-between">
            <div class="flex items-center gap-2">
              <i class="fa-solid fa-network-wired text-cyan-400"></i>
              <span class="font-semibold text-sm">Dynamic Multi-Agent Router (SQLite Persisted)</span>
            </div>
            <span class="text-xs text-slate-400">Routes to: Operations | Water & Lab | Sales | Info Desk</span>
          </div>
          <div id="chat-messages" class="flex-1 overflow-y-auto p-4 space-y-4">
            <div class="flex gap-3">
              <div class="w-8 h-8 rounded-lg bg-cyan-600 flex items-center justify-center shrink-0 text-sm">🦐</div>
              <div class="bg-slate-800/80 p-3.5 rounded-2xl rounded-tl-none max-w-2xl text-sm border border-slate-700/50">
                <p class="font-semibold text-cyan-300 mb-1">Hanuman Sri Hatcharies Assistant</p>
                <p>Namaste! I am your AI Hatchery Supervisor connected to our SQLite database. Ask technical guidance, check water parameters, compute seed yields, or book seeds for Andhra Pradesh farms.</p>
                <div class="mt-2 flex flex-wrap gap-2 text-xs">
                  <button onclick="sendQuickPrompt('What is the microalgae feeding schedule for Zoea 2?')" class="px-2 py-1 bg-slate-700 hover:bg-slate-600 rounded text-cyan-300">🌱 Zoea Feeding</button>
                  <button onclick="sendQuickPrompt('DO is 4.1 mg/L and ammonia is 0.15 mg/L in tank 3. What to do?')" class="px-2 py-1 bg-slate-700 hover:bg-slate-600 rounded text-rose-300">⚠️ Water Alert</button>
                  <button onclick="sendQuickPrompt('వనామి PL12 సీడ్ ధర ఎంత? కొవ్వూరు చెరువుకు పంపగలరా?')" class="px-2 py-1 bg-slate-700 hover:bg-slate-600 rounded text-amber-300">🇮🇳 Telugu Query</button>
                  <button onclick="sendQuickPrompt('I want to book 5 lakhs of Vannamei PL12 for Konaseema district.')" class="px-2 py-1 bg-slate-700 hover:bg-slate-600 rounded text-emerald-300">📦 Book Seed</button>
                </div>
              </div>
            </div>
          </div>
          <form onsubmit="handleChatSubmit(event)" class="p-3 border-t border-slate-800 flex gap-2">
            <input id="chat-input" type="text" placeholder="Type technical query, water reading, or booking in English or Telugu (తెలుగు)..." class="flex-1 bg-slate-900 border border-slate-700 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500">
            <button type="submit" class="bg-cyan-600 hover:bg-cyan-500 text-white px-5 py-2.5 rounded-xl text-sm font-medium transition flex items-center gap-2">
              <span>Send</span> <i class="fa-solid fa-paper-plane text-xs"></i>
            </button>
          </form>
        </div>

        <!-- Sidebar Info -->
        <div class="glass rounded-2xl p-5 space-y-4">
          <h2 class="text-sm font-semibold uppercase tracking-wider text-slate-400">Database Status</h2>
          <div id="quick-db-stats" class="space-y-2 text-xs">
            <div class="flex justify-between p-2.5 bg-slate-900/60 rounded-lg">
              <span class="text-slate-400">Active Bookings:</span>
              <b id="side-bookings" class="text-cyan-400">4</b>
            </div>
            <div class="flex justify-between p-2.5 bg-slate-900/60 rounded-lg">
              <span class="text-slate-400">Total Seed Booked:</span>
              <b id="side-lakhs" class="text-emerald-400">14.5 Lakhs</b>
            </div>
            <div class="flex justify-between p-2.5 bg-slate-900/60 rounded-lg">
              <span class="text-slate-400">Estimated Revenue:</span>
              <b id="side-rev" class="text-amber-400">₹6,41,250</b>
            </div>
            <div class="flex justify-between p-2.5 bg-slate-900/60 rounded-lg">
              <span class="text-slate-400">Water Log Entries:</span>
              <b id="side-wlogs" class="text-rose-400">1</b>
            </div>
          </div>
          <button onclick="setTab('database')" class="w-full mt-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-semibold flex items-center justify-center gap-2 border border-slate-700">
            <i class="fa-solid fa-terminal text-amber-400"></i> Open SQL Studio
          </button>
        </div>
      </div>
    </div>

    <!-- 2. SQL DATABASE STUDIO TAB -->
    <div id="tab-database" class="tab-panel hidden space-y-6">
      <!-- Database KPIs -->
      <div class="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div class="glass p-4 rounded-xl text-center">
          <p class="text-xs text-slate-400">Total Bookings</p>
          <p id="kpi-bookings" class="text-2xl font-bold text-cyan-400 mt-1">-</p>
        </div>
        <div class="glass p-4 rounded-xl text-center">
          <p class="text-xs text-slate-400">Total Seed Ordered</p>
          <p id="kpi-lakhs" class="text-2xl font-bold text-emerald-400 mt-1">-</p>
        </div>
        <div class="glass p-4 rounded-xl text-center">
          <p class="text-xs text-slate-400">Estimated Revenue</p>
          <p id="kpi-revenue" class="text-2xl font-bold text-amber-400 mt-1">-</p>
        </div>
        <div class="glass p-4 rounded-xl text-center">
          <p class="text-xs text-slate-400">Water Sensor Logs</p>
          <p id="kpi-water" class="text-2xl font-bold text-rose-400 mt-1">-</p>
        </div>
        <div class="glass p-4 rounded-xl text-center col-span-2 md:col-span-1">
          <p class="text-xs text-slate-400">Database Size (SQLite)</p>
          <p id="kpi-size" class="text-2xl font-bold text-purple-400 mt-1">-</p>
        </div>
      </div>

      <!-- SQL Query Studio -->
      <div class="glass rounded-2xl p-6 space-y-4">
        <div class="flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
          <div>
            <h2 class="text-lg font-bold text-white flex items-center gap-2">
              <i class="fa-solid fa-terminal text-amber-400"></i> Interactive SQLite Query Runner
            </h2>
            <p class="text-xs text-slate-400">Execute custom SQL queries directly against <code>hatchery.db</code>.</p>
          </div>
          <div class="flex flex-wrap gap-2 text-xs">
            <button onclick="setQuery('SELECT * FROM seed_bookings ORDER BY id DESC;')" class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded text-cyan-300">Bookings</button>
            <button onclick="setQuery('SELECT district, count(*) as count, sum(quantity_lakhs) as total_lakhs, sum(estimated_price_inr) as revenue FROM seed_bookings GROUP BY district;')" class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded text-amber-300">By District</button>
            <button onclick="setQuery('SELECT * FROM water_logs ORDER BY id DESC LIMIT 10;')" class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded text-rose-300">Water Logs</button>
            <button onclick="setQuery('SELECT * FROM batch_production ORDER BY id DESC;')" class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded text-emerald-300">Batch History</button>
            <button onclick="setQuery('SELECT * FROM chat_history ORDER BY id DESC LIMIT 10;')" class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 rounded text-purple-300">Chat History</button>
          </div>
        </div>

        <div class="flex gap-2">
          <input id="sql-input" type="text" value="SELECT * FROM seed_bookings ORDER BY id DESC;" class="flex-1 bg-slate-900 border border-slate-700 rounded-xl px-4 py-2.5 font-mono text-xs focus:outline-none focus:border-amber-500 text-amber-200">
          <button onclick="runSQL()" class="bg-amber-600 hover:bg-amber-500 text-white px-5 py-2.5 rounded-xl text-xs font-semibold flex items-center gap-2">
            <i class="fa-solid fa-play"></i> Run SQL
          </button>
        </div>

        <div id="sql-result-container" class="mt-4">
          <div class="overflow-x-auto border border-slate-800 rounded-xl">
            <table class="w-full text-left text-xs">
              <thead id="sql-thead" class="bg-slate-900 text-slate-400 font-mono"></thead>
              <tbody id="sql-tbody" class="divide-y divide-slate-800 font-mono">
                <tr><td class="p-4 text-center text-slate-500">Run a SQL query above to view relational records.</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <!-- 3. SEED BOOKINGS TAB -->
    <div id="tab-bookings" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6">
        <h2 class="text-lg font-bold text-white flex items-center gap-2 mb-4">
          <i class="fa-solid fa-clipboard-list text-emerald-400"></i> New Farmer Seed Booking (SQLite Insert)
        </h2>
        <form onsubmit="handleBookingSubmit(event)" class="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-4">
          <div>
            <label class="text-xs text-slate-400 block mb-1">Farmer Name</label>
            <input id="book-name" required placeholder="e.g. K. Venkata Rao" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Phone Number</label>
            <input id="book-phone" required placeholder="10-digit mobile" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">AP Farm District</label>
            <select id="book-district" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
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
            <select id="book-species" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
              <option value="Litopenaeus vannamei">L. vannamei (Whiteleg)</option>
              <option value="Penaeus monodon">P. monodon (Black Tiger)</option>
            </select>
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Commercial Stage</label>
            <select id="book-stage" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
              <option value="PL10">PL10</option>
              <option value="PL12" selected>PL12</option>
              <option value="PL15">PL15</option>
            </select>
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Quantity (Lakhs)</label>
            <input id="book-quantity" type="number" step="0.5" value="3.0" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Delivery Date</label>
            <input id="book-date" type="date" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div class="flex items-end">
            <button type="submit" class="w-full bg-emerald-600 hover:bg-emerald-500 text-white py-2.5 rounded-lg text-sm font-semibold transition flex items-center justify-center gap-2">
              <i class="fa-solid fa-save"></i> Save to SQLite
            </button>
          </div>
        </form>

        <div class="mt-8">
          <div class="flex items-center justify-between mb-3">
            <h3 class="text-sm font-semibold uppercase tracking-wider text-slate-400">Live Seed Bookings (Table: <code>seed_bookings</code>)</h3>
            <button onclick="loadBookings()" class="text-xs text-cyan-400 hover:underline"><i class="fa-solid fa-rotate"></i> Refresh</button>
          </div>
          <div class="overflow-x-auto border border-slate-800 rounded-xl">
            <table class="w-full text-left text-xs">
              <thead class="bg-slate-900 text-slate-400 uppercase">
                <tr>
                  <th class="p-3">ID</th>
                  <th class="p-3">Booking ID</th>
                  <th class="p-3">Farmer</th>
                  <th class="p-3">Phone</th>
                  <th class="p-3">District</th>
                  <th class="p-3">Species</th>
                  <th class="p-3">Stage</th>
                  <th class="p-3">Lakhs</th>
                  <th class="p-3">Price</th>
                  <th class="p-3">Delivery</th>
                  <th class="p-3">PCR Status</th>
                  <th class="p-3">Action</th>
                </tr>
              </thead>
              <tbody id="bookings-tbody" class="divide-y divide-slate-800">
                <tr><td colspan="12" class="p-4 text-center text-slate-500">Loading bookings from SQLite...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <!-- 4. WATER QUALITY TAB -->
    <div id="tab-water" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6">
        <h2 class="text-lg font-bold text-white flex items-center gap-2 mb-4">
          <i class="fa-solid fa-droplet text-cyan-400"></i> Water Quality Validator & SQLite Logger
        </h2>
        <div class="grid grid-cols-1 md:grid-cols-6 gap-4">
          <div>
            <label class="text-xs text-slate-400 block mb-1">Tank Identifier</label>
            <input id="wq-tank" type="text" value="LRT-Tank-02" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm font-mono text-cyan-300">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Temperature (°C) [28-30]</label>
            <input id="wq-temp" type="number" step="0.1" value="28.5" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Salinity (ppt) [28-35]</label>
            <input id="wq-sal" type="number" step="0.5" value="32.0" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">pH [7.8-8.3]</label>
            <input id="wq-ph" type="number" step="0.1" value="8.1" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">DO (mg/L) [>5.0]</label>
            <input id="wq-do" type="number" step="0.1" value="6.2" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Ammonia (mg/L) [&lt;0.1]</label>
            <input id="wq-ammonia" type="number" step="0.01" value="0.04" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
        </div>
        <div class="mt-4 flex gap-3">
          <button onclick="evaluateWater()" class="bg-cyan-600 hover:bg-cyan-500 text-white px-5 py-2.5 rounded-xl text-sm font-medium transition flex items-center gap-2">
            <i class="fa-solid fa-check"></i> Evaluate & Log to SQLite
          </button>
          <button onclick="setWaterPreset(26.0, 32.0, 8.0, 4.2, 0.15)" class="bg-slate-800 hover:bg-slate-700 text-slate-300 px-4 py-2 rounded-xl text-xs">
            Test Critical Anomaly Preset
          </button>
        </div>
        <div id="wq-result" class="mt-6 p-4 rounded-xl border border-slate-800 bg-slate-900/50 hidden"></div>

        <!-- Recent Water Logs -->
        <div class="mt-8">
          <h3 class="text-sm font-semibold uppercase tracking-wider text-slate-400 mb-3">Recent Water Logs (Table: <code>water_logs</code>)</h3>
          <div class="overflow-x-auto border border-slate-800 rounded-xl">
            <table class="w-full text-left text-xs">
              <thead class="bg-slate-900 text-slate-400 uppercase">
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
              <tbody id="water-logs-tbody" class="divide-y divide-slate-800">
                <tr><td colspan="9" class="p-4 text-center text-slate-500">Loading water logs...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <!-- 5. PRODUCTION MATH CALCULATOR TAB -->
    <div id="tab-calculator" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6">
        <h2 class="text-lg font-bold text-white flex items-center gap-2 mb-4">
          <i class="fa-solid fa-calculator text-indigo-400"></i> Shrimp Seed Production Math Calculator
        </h2>
        <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label class="text-xs text-slate-400 block mb-1">Number of Larval Tanks</label>
            <input id="calc-tanks" type="number" value="10" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Water Capacity per Tank (Liters)</label>
            <input id="calc-vol" type="number" value="20000" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Stocking Density (Nauplii/Liter)</label>
            <input id="calc-density" type="number" value="100" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
          <div>
            <label class="text-xs text-slate-400 block mb-1">Expected Survival Rate (%)</label>
            <input id="calc-survival" type="number" value="60" class="w-full bg-slate-900 border border-slate-700 rounded-lg p-2.5 text-sm">
          </div>
        </div>
        <button onclick="calculateYield()" class="mt-4 bg-indigo-600 hover:bg-indigo-500 text-white px-5 py-2.5 rounded-xl text-sm font-medium transition flex items-center gap-2">
          <i class="fa-solid fa-calculator"></i> Calculate & Save Batch to SQLite
        </button>
        <div id="calc-result" class="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4 hidden">
          <div class="p-4 bg-slate-900/60 rounded-xl border border-slate-800 text-center">
            <p class="text-xs text-slate-400">Total Water Volume</p>
            <p id="res-volume" class="text-2xl font-bold text-cyan-400 mt-1">200,000 L</p>
          </div>
          <div class="p-4 bg-slate-900/60 rounded-xl border border-slate-800 text-center">
            <p class="text-xs text-slate-400">Nauplii Stocked</p>
            <p id="res-nauplii" class="text-2xl font-bold text-amber-400 mt-1">20.00 M</p>
          </div>
          <div class="p-4 bg-slate-900/60 rounded-xl border border-slate-800 text-center">
            <p class="text-xs text-slate-400">Estimated Harvest (PL10-PL15)</p>
            <p id="res-pl" class="text-2xl font-bold text-emerald-400 mt-1">12.00 M PL</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 6. SOP & DISEASE LIBRARY TAB -->
    <div id="tab-sops" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6">
        <div class="flex flex-col md:flex-row items-center justify-between gap-4 mb-6">
          <h2 class="text-lg font-bold text-white flex items-center gap-2">
            <i class="fa-solid fa-book-medical text-rose-400"></i> Standard Operating Procedures & Biosecurity Library
          </h2>
          <input oninput="searchSOPs(this.value)" placeholder="Search SOPs, diseases, PCR, stress tests..." class="bg-slate-900 border border-slate-700 rounded-lg px-4 py-2 text-xs w-full md:w-80">
        </div>
        <div id="sops-container" class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <!-- Loaded dynamically -->
        </div>
      </div>
    </div>

    <!-- 7. REGRESSION SUITE TAB -->
    <div id="tab-tests" class="tab-panel hidden space-y-6">
      <div class="glass rounded-2xl p-6">
        <div class="flex items-center justify-between mb-4">
          <div>
            <h2 class="text-lg font-bold text-white flex items-center gap-2">
              <i class="fa-solid fa-vial-circle-check text-purple-400"></i> Automated Hatchery Regression Test Suite
            </h2>
            <p class="text-xs text-slate-400">Validates biological criteria, feeding transitions, math, and Indian regulatory compliance.</p>
          </div>
          <button onclick="runSuite()" class="bg-purple-600 hover:bg-purple-500 text-white px-4 py-2 rounded-xl text-xs font-semibold">
            Execute All Tests
          </button>
        </div>
        <div id="test-metrics" class="mb-4 hidden p-3 bg-slate-900/60 rounded-xl border border-slate-800 flex items-center gap-6 text-xs">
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

  <script>
    function setTab(tabId) {
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.add('hidden'));
      document.querySelectorAll('.tab-btn').forEach(b => {
        b.classList.remove('tab-active');
        b.classList.add('text-slate-400');
      });
      document.getElementById('tab-' + tabId).classList.remove('hidden');
      const activeBtn = document.getElementById('tab-btn-' + tabId);
      activeBtn.classList.add('tab-active');
      activeBtn.classList.remove('text-slate-400');

      if (tabId === 'database') { loadDBStats(); runSQL(); }
      if (tabId === 'bookings') loadBookings();
      if (tabId === 'water') loadWaterLogs();
      if (tabId === 'sops') loadSOPs();
    }

    // Database Stats
    async function loadDBStats() {
      const res = await fetch('/api/db/stats');
      const data = await res.json();
      document.getElementById('kpi-bookings').innerText = data.total_bookings;
      document.getElementById('kpi-lakhs').innerText = data.total_lakhs + ' L';
      document.getElementById('kpi-revenue').innerText = '₹' + data.total_revenue_inr.toLocaleString();
      document.getElementById('kpi-water').innerText = data.total_water_logs;
      document.getElementById('kpi-size').innerText = data.db_size_kb + ' KB';

      document.getElementById('side-bookings').innerText = data.total_bookings;
      document.getElementById('side-lakhs').innerText = data.total_lakhs + ' Lakhs';
      document.getElementById('side-rev').innerText = '₹' + data.total_revenue_inr.toLocaleString();
      document.getElementById('side-wlogs').innerText = data.total_water_logs;
      document.getElementById('hdr-db-size').innerText = data.db_size_kb + ' KB';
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
        tbody.innerHTML = `<tr><td class="p-3 text-rose-300">${data.error}</td></tr>`;
        return;
      }

      if (!data.columns.length) {
        thead.innerHTML = '<tr><th class="p-3">Result</th></tr>';
        tbody.innerHTML = '<tr><td class="p-3 text-slate-500">Query executed successfully (0 rows returned).</td></tr>';
        return;
      }

      thead.innerHTML = '<tr>' + data.columns.map(c => `<th class="p-3 uppercase text-slate-400">${c}</th>`).join('') + '</tr>';
      tbody.innerHTML = data.rows.map(r => `
        <tr class="hover:bg-slate-800/50">
          ${r.map(cell => `<td class="p-3 text-slate-200">${cell !== null ? cell : '<i class="text-slate-600">null</i>'}</td>`).join('')}
        </tr>
      `).join('');
      loadDBStats();
    }

    // Chat
    async function handleChatSubmit(e) {
      e.preventDefault();
      const input = document.getElementById('chat-input');
      const text = input.value.trim();
      if (!text) return;
      input.value = '';

      appendChatMessage('Farmer / Technician', text, 'user');

      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: text })
        });
        const data = await res.json();
        appendChatMessage(data.department || 'Assistant', data.reply, 'assistant', data.intent);
        loadDBStats();
      } catch (err) {
        appendChatMessage('System', 'Error communicating with server: ' + err, 'error');
      }
    }

    function sendQuickPrompt(promptText) {
      document.getElementById('chat-input').value = promptText;
      document.querySelector('#tab-chat form').dispatchEvent(new Event('submit'));
    }

    function appendChatMessage(sender, text, role, intent) {
      const box = document.getElementById('chat-messages');
      const div = document.createElement('div');
      div.className = 'flex gap-3 ' + (role === 'user' ? 'justify-end' : '');
      const formatted = text.replace(/\\n/g, '<br>');
      const badge = intent ? `<span class="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 ml-2">${intent}</span>` : '';

      div.innerHTML = role === 'user'
        ? `<div class="bg-cyan-700/80 text-white p-3.5 rounded-2xl rounded-tr-none max-w-xl text-sm border border-cyan-500/30">${formatted}</div>`
        : `<div class="w-8 h-8 rounded-lg bg-cyan-600 flex items-center justify-center shrink-0 text-sm">🦐</div>
           <div class="bg-slate-800/80 p-3.5 rounded-2xl rounded-tl-none max-w-2xl text-sm border border-slate-700/50">
             <p class="font-semibold text-cyan-300 text-xs mb-1 flex items-center">${sender} ${badge}</p>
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
      resultBox.className = 'mt-6 p-4 rounded-xl border text-sm ' + (isOpt ? 'border-emerald-500/40 bg-emerald-950/30 text-emerald-300' : 'border-rose-500/40 bg-rose-950/30 text-rose-300');
      resultBox.innerHTML = `<b>${isOpt ? '✓ OPTIMAL STATUS' : '⚠️ ANOMALY DETECTED'} (Saved in water_logs table)</b><pre class="mt-2 font-sans whitespace-pre-wrap">${data.diagnosis}</pre>`;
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
        tbody.innerHTML = '<tr><td colspan="9" class="p-3 text-center text-slate-500">No logs found in SQLite.</td></tr>';
        return;
      }
      data.forEach(w => {
        const isOpt = w.status === 'OPTIMAL';
        tbody.innerHTML += `
          <tr class="hover:bg-slate-800/40 font-mono">
            <td class="p-3 text-slate-400">#${w.id}</td>
            <td class="p-3 font-semibold text-cyan-300">${w.tank_id}</td>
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
      loadDBStats();
    }

    // Bookings
    async function loadBookings() {
      const res = await fetch('/api/bookings');
      const data = await res.json();
      const tbody = document.getElementById('bookings-tbody');
      tbody.innerHTML = '';
      if (!data.length) {
        tbody.innerHTML = '<tr><td colspan="12" class="p-4 text-center text-slate-500">No bookings found in SQLite database.</td></tr>';
        return;
      }
      data.forEach(r => {
        tbody.innerHTML += `
          <tr class="hover:bg-slate-800/40">
            <td class="p-3 font-mono text-slate-500">#${r.id}</td>
            <td class="p-3 font-mono text-cyan-400">${r.booking_id || '-'}</td>
            <td class="p-3 font-medium text-white">${r.farmer_name}</td>
            <td class="p-3">${r.phone}</td>
            <td class="p-3">${r.district}</td>
            <td class="p-3">${r.species}</td>
            <td class="p-3"><span class="px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 font-semibold">${r.pl_stage}</span></td>
            <td class="p-3 font-bold text-white">${r.quantity_lakhs} L</td>
            <td class="p-3 text-amber-300">₹${(r.estimated_price_inr || 0).toLocaleString()}</td>
            <td class="p-3">${r.delivery_date}</td>
            <td class="p-3"><span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-semibold text-[10px]">${r.pcr_status}</span></td>
            <td class="p-3">
              <button onclick="deleteBooking(${r.id})" class="text-rose-400 hover:text-rose-300 text-xs" title="Delete from SQLite"><i class="fa-solid fa-trash"></i></button>
            </td>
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
        delivery_date: document.getElementById('book-date').value || new Date().toISOString().split('T')[0]
      };
      await fetch('/api/book', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      alert('Seed Booking Confirmed and saved to SQLite for ' + payload.farmer_name + '!');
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
        <div class="p-4 bg-slate-900/60 rounded-xl border border-slate-800 hover:border-slate-700 transition">
          <div class="flex items-center justify-between text-xs mb-2">
            <span class="font-bold text-cyan-400">${s.title}</span>
            <span class="font-mono text-slate-500 text-[10px]">${s.id}</span>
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
      list.innerHTML = '<p class="text-xs text-cyan-400 animate-pulse">Executing automated regression suite...</p>';
      const res = await fetch('/api/run-tests', { method: 'POST' });
      const data = await res.json();

      document.getElementById('test-metrics').classList.remove('hidden');
      document.getElementById('test-total').innerText = data.total;
      document.getElementById('test-passed').innerText = data.passed;
      document.getElementById('test-acc').innerText = data.accuracy;

      list.innerHTML = data.results.map(r => `
        <div class="p-3.5 bg-slate-900/60 rounded-xl border border-slate-800 flex items-start justify-between text-xs">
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

    // Init
    document.getElementById('book-date').value = new Date().toISOString().split('T')[0];
    loadDBStats();
  </script>
</body>
</html>
"""

def run_server():
    global PORT
    for try_port in [5000, 8000, 8888, 9000]:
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
    print(f"🦐 HANUMAN SRI HATCHERIES - ALL-IN-ONE WEB APPLICATION WITH SQLITE DB")
    print(f"   Server running on http://{HOST}:{PORT}")
    print(f"   Database: {database.DB_PATH}")
    print("=" * 75)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
