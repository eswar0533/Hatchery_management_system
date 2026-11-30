# Shrimp Hatchery Management System - Agentic AI
# Day 3 - Task 3: Your First Agent & LangChain in Aquaculture
# Domain: Hanuman Sri Hatcharies / Coastal Aquaculture (AP)

import os
import csv
import json

# Retrieve API key with support for both Google Colab Secrets and local environment
try:
    from google.colab import userdata
    api_key = userdata.get("agent1") or userdata.get("GROQ_API_KEY")
except ImportError:
    api_key = os.environ.get("agent1") or os.environ.get("GROQ_API_KEY")

if not api_key:
    raise ValueError("Groq API key not found. Please set 'agent1' or 'GROQ_API_KEY'.")

os.environ["GROQ_API_KEY"] = api_key

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage, AIMessage

# ==============================================================================
# 1. DOMAIN SPECIFICATION & SYSTEM PROMPT
# ==============================================================================

MODEL = "openai/gpt-oss-20b"

HATCHERY_KNOWLEDGE = {
    "species": ["Litopenaeus vannamei (Whiteleg)", "Penaeus monodon (Black Tiger)"],
    "stages": {
        "Nauplii": "5 substages (N1–N5). Yolk absorption, non-feeding.",
        "Zoea": "3 substages (Z1–Z3). Feeds on microalgae (Chaetoceros, Thalassiosira, Tetraselmis).",
        "Mysis": "3 substages (M1–M3). Feeds on microalgae and Artemia nauplii live feed.",
        "Post-larvae": "PL1 to PL15. Commercial seed dispatch at PL10–PL15 with Artemia and micro-diets."
    },
    "water_standards": "Temp 28–30°C, Salinity 28–35 ppt, pH 7.8–8.3, DO > 5.0 mg/L, TAN & Nitrite near 0 mg/L.",
    "biosecurity": "Mandatory PCR screening for WSSV, IHHNV, EHP, AHPND, and Vibrio control.",
    "regulatory": "Coastal Aquaculture Authority (CAA) registration and MPEDA certification.",
    "production_formula": "PL Output = (Tank Count * Tank Volume in Liters * Stocking Density/L) * (Survival Rate / 100)"
}

SYSTEM = """
ROLE:
You are an expert AI Aquaculture Engineer representing Hanuman Sri Hatcharies.

FACTS:
Hatchery Knowledge Base:
{knowledge_base}

RULES:
1. Always base factual responses regarding water quality, stages, feeding, and formulas on the FACTS provided above.
2. For production yield calculations, show the arithmetic clearly:
   PL Output = Total Liters * Nauplii/L * Survival Rate. (e.g. 200,000 L * 100 nauplii/L * 60% = 12 million PL).
3. If asked about larval feed, specify Chaetoceros/Thalassiosira for Zoea and Artemia nauplii for Mysis/PL.
4. If asked about regulation in India, mention Coastal Aquaculture Authority (CAA) and MPEDA.
5. If information is outside your facts, state that on-site hatchery laboratory verification is required.
6. Provide structured, accurate, and professional answers.
"""

# ==============================================================================
# 2. LANGCHAIN LCEL CHAIN WITH MEMORY
# ==============================================================================

llm = ChatGroq(
    model=MODEL,
    temperature=0.2
)

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM),
    MessagesPlaceholder("history"),
    ("human", "{question}")
])

# LCEL Pipeline: Prompt -> LLM -> String Output Parser
chain = prompt | llm | StrOutputParser()

# ==============================================================================
# 3. REGRESSION EVALUATION SUITE
# ==============================================================================

def run_regression_suite(csv_file_path: str = "day3/tests.csv"):
    """Reads test cases from CSV, invokes LCEL chain, and evaluates factual accuracy."""
    if not os.path.exists(csv_file_path):
        print(f"[ERROR] Test suite file '{csv_file_path}' not found.")
        return

    print("=" * 75)
    print("RUNNING AUTOMATED HATCHERY REGRESSION TEST SUITE")
    print("=" * 75)

    passed_count = 0
    total_count = 0

    with open(csv_file_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            total_count += 1
            test_id = row["id"]
            query = row["query"]
            expected = row["expected_keyword"].strip().lower()
            category = row["category"]

            # Execute chain with empty short-term history for isolated unit testing
            response = chain.invoke({
                "knowledge_base": json.dumps(HATCHERY_KNOWLEDGE, indent=2),
                "history": [],
                "question": query
            })

            # Check if expected keyword appears in generated response
            is_pass = expected in response.lower()
            if is_pass:
                passed_count += 1
                status = "PASS [✓]"
            else:
                status = "FAIL [✗]"

            print(f"Test #{test_id} [{category}] - {status}")
            print(f"  Query: {query}")
            print(f"  Expected Keyword: '{expected}'")
            print(f"  Snippet: {response[:120].strip()}...\n")

    accuracy = (passed_count / total_count) * 100 if total_count > 0 else 0
    print("=" * 75)
    print(f"EVALUATION SUMMARY: {passed_count}/{total_count} PASSED ({accuracy:.1f}% Accuracy)")
    print("=" * 75)

# ==============================================================================
# 4. CONVERSATIONAL DEMO WITH MEMORY
# ==============================================================================

def demonstrate_conversational_memory():
    """Demonstrates multi-turn memory holding state across queries."""
    print("\n" + "=" * 75)
    print("DEMONSTRATING MULTI-TURN CONVERSATION WITH LANGCHAIN LCEL")
    print("=" * 75)

    conversation_history = []
    sample_turns = [
        "What are the substages of shrimp larvae right after hatching?",
        "What feed do they require during this initial stage?",
        "Once they reach Mysis 2, what live feed should our hatchery prepare?"
    ]

    for turn in sample_turns:
        print(f"\n[FARMER / TECHNICIAN]: {turn}")
        reply = chain.invoke({
            "knowledge_base": json.dumps(HATCHERY_KNOWLEDGE, indent=2),
            "history": conversation_history,
            "question": turn
        })
        print(f"[ASSISTANT]:\n{reply}")
        conversation_history.append(HumanMessage(content=turn))
        conversation_history.append(AIMessage(content=reply))

if __name__ == "__main__":
    # 1. Run Automated Evaluation Suite
    csv_path = os.path.join(os.path.dirname(__file__), "tests.csv")
    run_regression_suite(csv_path)

    # 2. Run Conversational Memory Demonstration
    demonstrate_conversational_memory()
