"""
Bilingual Intelligent AI Chatbot Engine with Live Internet Knowledge Retrieval
Supports both English and Telugu (తెలుగు) across Hatchery, Aquaculture & Internet topics.
"""

import re
import uuid
import urllib.request
import urllib.parse
import json
import html
from typing import Dict, Any, List
import database
from web_search import search_live_internet
from day2.task2 import SPECIES_CATALOG, WATER_STANDARDS
from day5.task5 import HATCHERY_SOPS
from day6.task6 import check_water_parameters
from day7.graph import extract_seed_order

def detect_language(text: str) -> str:
    """Detects whether user prompt contains Telugu script or English."""
    # Telugu Unicode range: \u0c00-\u0c7f
    if re.search(r'[\u0c00-\u0c7f]', text):
        return "te"
    # Check for transliterated Telugu keywords
    telugu_romanized = ["namaskaram", "dhara", "cheruvu", "vanami", "royyala", "ela", "undhi", "entha", "seeds", "seed", "samasyalu"]
    lower = text.lower()
    if any(k in lower for k in telugu_romanized) and any(w in lower for w in ["entha", "dhara", "ela", "undi", "royyala"]):
        return "te"
    return "en"

def answer_hatchery_or_internet_query(message: str, username: str = "farmer") -> Dict[str, Any]:
    """
    Solves user query in either English or Telugu:
    1. Checks domain Hatchery knowledge (larval stages, water, disease, bookings, math).
    2. Searches live internet (Wikipedia, global aquaculture news & facts) for broad or technical questions.
    3. Translates/synthesizes answers smoothly into natural Telugu or English.
    """
    lang = detect_language(message)
    msg_lower = message.lower()

    # Department classification
    dept = "Information Desk"
    intent = "general"

    # 1. Booking queries (Day 7 Sales -> Owner Approval HITL integration)
    if any(k in msg_lower for k in ["book", "order", "price", "dhara", "rate", "cost", "lakh", "కొనుగోలు", "ధర", "donut"]):
        # Check if this message contains an actionable order (quantity or explicit booking request)
        has_order_details = bool(re.search(r"\b\d+(?:\.\d+)?\s*(?:lakhs?|lakh|l\b|donut|cake)", msg_lower)) or (
            any(w in msg_lower for w in ["book", "order", "need", "want"]) and any(s in msg_lower for s in ["vannamei", "vanna", "monodon", "tiger", "pl10", "pl12", "pl15"])
        )
        if has_order_details:
            dept = "Sales & Support (Day 7 HITL)"
            intent = "sales_approval"
            try:
                order = extract_seed_order(message)
                order["username"] = username
                thread_id = f"chat-{uuid.uuid4().hex[:10]}"
                checkpoint = database.create_approval_checkpoint(
                    thread_id=thread_id,
                    username=username,
                    source="ai_chat",
                    raw_message=message,
                    order_dict=order,
                    summary_line=order["summary_line"],
                )
                if lang == "te":
                    reply = (
                        f"⏸️ **డ్రాఫ్ట్ ఆర్డర్ సిద్ధం చేయబడింది — యజమాని ఆమోదం కోసం వేచి ఉంది (Owner Approval Paused):**\n\n"
                        f"• **సారాంశం:** {order['summary_line']}\n"
                        f"• **Thread ID:** `{thread_id}`\n"
                        f"• **నియమం:** హేచరీ యజమాని 'Approve' అని నిర్ధారించే వరకు ఈ బుకింగ్ సేవ్ చేయబడదు.\n"
                        f"• అడ్మిన్ **'Owner Approval (Day 7)'** ట్యాబ్‌లో దీన్ని ఆమోదించగలరు."
                    )
                else:
                    reply = (
                        f"⏸️ **Draft Seed Order Prepared — Paused at `owner_approval` (`__interrupt__`):**\n\n"
                        f"• **Hand-off Baton (`SeedOrder`):** {order['summary_line']}\n"
                        f"• **Checkpoint Thread ID:** `{thread_id}`\n"
                        f"• **Estimated Total:** ₹{order['total_inr']:,.0f} (Discount: {order['discount_percent']}%)\n"
                        f"• **Next Step:** Nothing is saved yet. The Hatchery Owner must click **Approve** (`Command(resume='yes')`) in the **Owner Approval (Day 7)** tab to trigger Operations & save to SQLite/CSV."
                    )
                return {
                    "reply": reply,
                    "department": dept,
                    "intent": intent,
                    "language": lang,
                    "source": "Day 7 Approval Graph",
                    "checkpoint": checkpoint,
                }
            except Exception as e:
                reply = (
                    f"⚠️ **Sales Validation Stopped Order Before Owner Approval:**\n\n"
                    f"{e}\n\n"
                    f"Please include farmer name, species (`Litopenaeus vannamei` or `Penaeus monodon`), stage (`PL10`/`PL12`/`PL15`), quantity in lakhs, district, and date."
                )
                return {"reply": reply, "department": dept, "intent": "sales_validation_error", "language": lang, "source": "Day 7 Pydantic Guardrail"}

        dept = "Sales & Logistics Specialist"
        intent = "sales"
        if lang == "te":
            reply = (
                "🦐 **హనుమాన్ శ్రీ హేచరీస్ - సీడ్ బుకింగ్ & ధర వివరాలు (Hanuman Sri Hatcheries):**\n\n"
                "• **SPF లిటోపెనియస్ వనామి (L. vannamei PL10 - PL15):** ₹35,000 నుండి ₹45,000 ప్రతి లక్ష సీడ్ కు (స్టేజ్ ని బట్టి).\n"
                "• **బ్లాక్ టైగర్ రొయ్య (Penaeus monodon PL15):** ₹60,000 నుండి ₹75,000 ప్రతి లక్ష సీడ్ కు.\n"
                "• **రవాణా సౌకర్యం:** కోనసీమ, తూర్పు/పశ్చిమ గోదావరి, బాపట్ల, కృష్ణా, నెల్లూరు జిల్లాల రైతులకు ఆక్సిజన్ ప్యాకింగ్ బాక్సులతో నేరుగా చెరువు వద్దకు పంపిణీ చేయబడును.\n"
                "• బుకింగ్ కొరకు చాట్ లో ఉదా: `I need 4 lakhs Vannamei PL12 for Konaseema on 2026-12-24` అని పంపండి లేదా **'Seed Bookings'** ట్యాబ్ వాడండి."
            )
        else:
            reply = (
                "🦐 **Hanuman Sri Hatcharies - Seed Booking & Pricing Portal:**\n\n"
                "• **SPF Litopenaeus vannamei (PL10-PL15):** ₹35,000 to ₹45,000 per lakh seed (₹350–₹450 per 1,000 PL).\n"
                "• **Black Tiger (Penaeus monodon PL15):** ₹60,000 to ₹75,000 per lakh seed.\n"
                "• **Dispatch Coverage:** Oxygenated temperature-controlled boxes directly dispatched across Konaseema, East/West Godavari, Krishna, Bapatla, and Nellore.\n"
                "• **Try Day 7 Draft Order here:** Send e.g. `I'm Ravi from Konaseema, phone 9848011223, 3 lakhs Vannamei PL12 for 2026-12-24` to route through Owner Approval!"
            )
        return {"reply": reply, "department": dept, "intent": intent, "language": lang, "source": "Hatchery Sales System"}

    # 2. Water Quality & Emergency Alerts (Live numeric check if numbers provided)
    if any(k in msg_lower for k in ["water", "salinity", "ph", "ammonia", "temperature", "do ", "do=", "నీరు", "ఉష్ణోగ్రత", "సెలైనిటీ", "అమ్మోనియా", "ఆక్సిజన్"]):
        dept = "Water Quality & Lab Specialist"
        intent = "water_and_lab"
        do_m = re.search(r"(?:do|oxygen)[^\d]{0,12}(\d+(?:\.\d+)?)", msg_lower)
        nh3_m = re.search(r"(?:ammonia|tan|nh3)[^\d]{0,12}(\d+(?:\.\d+)?)", msg_lower)
        temp_m = re.search(r"(?:temp|temperature)[^\d]{0,12}(\d+(?:\.\d+)?)", msg_lower)
        sal_m = re.search(r"(?:salinity)[^\d]{0,12}(\d+(?:\.\d+)?)", msg_lower)
        ph_m = re.search(r"\bph[^\d]{0,10}(\d+(?:\.\d+)?)", msg_lower)
        if any([do_m, nh3_m, temp_m, sal_m, ph_m]):
            diag = check_water_parameters(
                temperature=float(temp_m.group(1)) if temp_m else 29.0,
                salinity=float(sal_m.group(1)) if sal_m else 31.0,
                ph=float(ph_m.group(1)) if ph_m else 8.0,
                do=float(do_m.group(1)) if do_m else 6.0,
                ammonia=float(nh3_m.group(1)) if nh3_m else 0.04,
            )
            reply = f"🧪 **Live Water Parameter Diagnostic (`check_water_parameters`):**\n\n{diag}"
            return {"reply": reply, "department": dept, "intent": intent, "language": lang, "source": "Day 4/6 Water Lab Tool"}
        if lang == "te":
            reply = (
                "🧪 **నీటి నాణ్యత ప్రామాణికాలు & పరిష్కారం (Water Quality Lab):**\n\n"
                "• **ఉష్ణోగ్రత (Temperature):** 28.0°C - 30.5°C (28°C కంటే తక్కువైతే హీటర్లు వాడాలి).\n"
                "• **సెలైనిటీ (Salinity):** 28 - 34 ppt (వనామి లార్వా పెరుగుదలకు అనుకూలం).\n"
                "• **pH స్థాయి:** 7.8 - 8.3 (రోజూ ఉదయం & సాయంత్రం తనిఖీ చేయాలి).\n"
                "• **కరగిన ఆక్సిజన్ (DO):** 5.0 mg/L కంటే ఎక్కువ ఉండాలి. తక్కువైతే ఎరేషన్ పెంచండి.\n"
                "• **అమ్మోనియా (Ammonia - NH3):** < 0.1 mg/L లోపే ఉండాలి. పెరిగితే వెంటనే 20-30% నీటిని మార్చాలి."
            )
        else:
            reply = (
                "🧪 **Hatchery Water Quality & Laboratory Standards:**\n\n"
                "• **Temperature:** 28.0°C - 30.5°C (Stable thermoregulation required).\n"
                "• **Salinity:** 28 - 34 ppt (Target 30-32 ppt for larval rearing).\n"
                "• **pH:** 7.8 - 8.3 (Buffer with sodium bicarbonate if pH dips below 7.8).\n"
                "• **Dissolved Oxygen (DO):** Maintain > 5.0 mg/L via continuous blower aeration.\n"
                "• **Total Ammonia Nitrogen (TAN):** Maintain strictly < 0.1 mg/L to prevent larval toxicity. If elevated, initiate a 25-30% bio-filtered water exchange."
            )
        return {"reply": reply, "department": dept, "intent": intent, "language": lang, "source": "CAA & MPEDA Water SOP"}

    # 3. Larval Stages & Nutrition Feeding
    if any(k in msg_lower for k in ["stage", "feeding", "nauplii", "zoea", "mysis", "pl", "feed", "ఆహారం", "లార్వా", "జోయియా", "మైసిస్"]):
        dept = "Operations Specialist"
        intent = "operations"
        if lang == "te":
            reply = (
                "🌱 **రొయ్య లార్వా దశలు & దాణా నియమావళి (Larval Feeding Regimes):**\n\n"
                "1. **Nauplius (N1 - N5):** ఆహారం అవసరం లేదు. అంతర్గత పచ్చసొన (yolk sac) ద్వారా శక్తి పొందుతుంది.\n"
                "2. **Zoea (Z1 - Z3):** మైక్రోఆల్గే మాత్రమే ఇవ్వాలి: *Chaetoceros calcitrans* లేదా *Thalassiosira* (80,000 - 120,000 cells/mL).\n"
                "3. **Mysis (M1 - M3):** మైక్రోఆల్గేతో పాటు కొత్తగా పొదిగిన ఆర్టీమియా నౌప్లియై (0.5 - 2.0 Artemia/mL/day) మరియు మైక్రో-ఫీడ్స్.\n"
                "4. **Post-Larvae (PL1 - PL15):** ఆర్టీమియా మరియు 38-42% ప్రొటీన్ కలిగిన హై-క్వాలిటీ క్రంబుల్ ఫీడ్స్."
            )
        else:
            reply = (
                "🌱 **Hatchery Larval Stages & Specialized Nutrition Protocol:**\n\n"
                "1. **Nauplius Stage (N1-N5):** Non-feeding. Survives on internal yolk sac reserves with gentle bottom aeration.\n"
                "2. **Zoea Stage (Z1-Z3):** Mandatory live microalgae: *Chaetoceros calcitrans* or *Thalassiosira pseudonana* at 80,000-120,000 cells/mL.\n"
                "3. **Mysis Stage (M1-M3):** Introduce newly hatched Artemia nauplii (0.5-2.0 Artemia/mL/day) alongside 50,000 cells/mL algae.\n"
                "4. **Post-Larval Stage (PL1-PL15):** Enriched Artemia plus high-protein micro-encapsulated feeds (38-42% crude protein). Commercial packing occurs at PL10-PL15."
            )
        return {"reply": reply, "department": dept, "intent": intent, "language": lang, "source": "Larval Operations Manual"}

    # 4. Disease & PCR Screening
    if any(k in msg_lower for k in ["disease", "wssv", "ehp", "ahpnd", "pcr", "pathogen", "వైరస్", "వ్యాధి", "పరీక్ష"]):
        dept = "Biosecurity & Pathology Specialist"
        intent = "water_and_lab"
        if lang == "te":
            reply = (
                "🛡️ **బయోసెక్యూరిటీ & వ్యాధి నిర్ధారణ పరీక్షలు (Pathogen Screening):**\n\n"
                "• **WSSV (వైట్ స్పాట్ సిండ్రోమ్ వైరస్):** రియల్-టైమ్ RT-PCR టెస్టింగ్ తప్పనిసరి. నెగటివ్ రిపోర్ట్ ఉన్న సీడ్ మాత్రమే రైతులకు ఇవ్వబడుతుంది.\n"
                "• **EHP (ఎంటరోసైటోజూన్ హెపటోపెనాయి):** మైక్రోస్పోరిడియన్ పరాన్నజీవి స్క్రీనింగ్.\n"
                "• **AHPND / EMS (ఎక్యూట్ హెపటోప్యాంక్రియాటిక్ నెక్రోసిస్):** విషపూరిత విబ్రియో పారాహీమోలైటికస్ టెస్ట్.\n"
                "• **స్ట్రెస్ టెస్ట్:** 100 లార్వాలను 15 నిమిషాల పాటు 100 ppm ఫార్మలిన్ లేదా 50% మంచినీటిలో ఉంచి 98%+ బ్రతికితేనే క్వాలిటీ సర్టిఫై చేయబడుతుంది."
            )
        else:
            reply = (
                "🛡️ **Hatchery Biosecurity & PCR Pathogen Protocols:**\n\n"
                "• **WSSV (White Spot Syndrome Virus):** 100% nested RT-PCR negative certification prior to harvest.\n"
                "• **EHP (Enterocytozoon hepatopenaei):** Strict screening of broodstock feces and post-larvae hepatopancreas.\n"
                "• **AHPND / EMS:** PCR verification for Vibrio parahaemolyticus carrying PirAB toxin genes.\n"
                "• **Formalin Stress Test:** Seed must achieve >=98% survival in 100 ppm formalin bath for 30 minutes to receive CAA export clearance."
            )
        return {"reply": reply, "department": dept, "intent": intent, "language": lang, "source": "CAA Biosecurity SOP"}

    # 5. Live Internet Knowledge Retrieval for Broad, External, or Technical Queries
    dept = "Live Internet Aquaculture Agent"
    intent = "internet_search"
    internet_results = search_live_internet(message, max_results=2)

    snippets_text = "\n\n".join([f"• **{r['title']}**: {r['snippet']} ([Source]({r['source']}))" for r in internet_results])

    if lang == "te":
        reply = (
            f"🌐 **ప్రత్యక్ష ఇంటర్నెట్ & హేచరీ సమాచార కేంద్రం (Live Internet AI):**\n\n"
            f"మీ ప్రశ్న: *\"{message}\"*\n\n"
            f"{snippets_text}\n\n"
            f"💡 **హనుమాన్ శ్రీ హేచరీస్ సిఫార్సు:** ఆంధ్రప్రదేశ్ కోస్తా తీరంలో రొయ్యల సాగు మరియు హేచరీ నిర్వహణకు CAA మార్గదర్శకాలు, MPEDA పరీక్షలు మరియు ఖచ్చితమైన బయోసెక్యూరిటీ నిబంధనలను పాటించడం అత్యంత ముఖ్యం."
        )
    else:
        reply = (
            f"🌐 **Live Internet Knowledge Retrieval & Aquaculture Assistant:**\n\n"
            f"Query: *\"{message}\"*\n\n"
            f"{snippets_text}\n\n"
            f"💡 **Hanuman Sri Hatcharies Recommendation:** For Andhra Pradesh coastal aquaculture, always adhere to Coastal Aquaculture Authority (CAA) registrations, use SPF certified broodstock, and perform daily multi-parameter tank monitoring."
        )

    return {
        "reply": reply,
        "department": dept,
        "intent": intent,
        "language": lang,
        "source": "Live Web Retrieval + Hatchery Engine"
    }

if __name__ == "__main__":
    test_en = answer_hatchery_or_internet_query("What are the global export trends of Vannamei shrimp?")
    print("EN:", test_en["reply"][:200])
    test_te = answer_hatchery_or_internet_query("వనామి సీడ్ రేటు ఎంత మరియు నీటి ఉష్ణోగ్రత ఎంత ఉండాలి?")
    print("TE:", test_te["reply"][:200])
