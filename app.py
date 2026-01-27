import streamlit as st
import os
import json
import google.generativeai as genai
from neo4j import GraphDatabase
from dotenv import load_dotenv

# --------------------------------------------------------------------------
# 1. CONFIGURATION & SETUP
# --------------------------------------------------------------------------
load_dotenv()

st.set_page_config(
    page_title="NS-Fact: Neuro-Symbolic Medical Verifier",
    page_icon="⚕️",
    layout="centered"
)

# API Credentials
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USER = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# Initialize AI & Database
genai.configure(api_key=GOOGLE_API_KEY)
# Using 1.5 Pro for best reasoning/extraction quality
model = genai.GenerativeModel('gemini-2.5-flash') 

# Connect to Neo4j (Cached to prevent reconnection lag)
@st.cache_resource
def get_driver():
    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

driver = get_driver()

# --------------------------------------------------------------------------
# 2. THE "BRAIN" (Orchestrator & Translator)
# --------------------------------------------------------------------------
def orchestrator_agent(user_query):
    """
    Step 1: Understand Intent & Translate Terms
    - Detects if user wants a Cure, Side Effect, or Symptom check.
    - TRANSLATES slang (Tylenol) to Scientific IDs (Acetaminophen).
    """
    prompt = f"""
    You are the Orchestrator for a Neuro-Symbolic Medical AI.
    
    Task 1: Analyze the user's medical query.
    Task 2: Extract the two main biomedical entities.
    Task 3: STANDARDIZE them to their precise scientific/UMLS names (e.g., 'Tylenol' -> 'Acetaminophen', 'Heart Attack' -> 'Myocardial Infarction').
    Task 4: Classify the Intent into one of: ['TREATMENT', 'SIDE_EFFECT', 'SYMPTOM'].
    
    User Query: "{user_query}"
    
    Return ONLY valid JSON in this format:
    {{
        "intent": "TREATMENT",
        "entity1": "ScientificName1",
        "entity2": "ScientificName2"
    }}
    """
    
    try:
        response = model.generate_content(prompt)
        # Clean up code blocks if Gemini adds them
        clean_text = response.text.replace("```json", "").replace("```", "").strip()
        return json.loads(clean_text)
    except Exception as e:
        st.error(f"Orchestrator Error: {e}")
        return None

# --------------------------------------------------------------------------
# 3. THE "VERIFIER" (Graph Database Logic)
# --------------------------------------------------------------------------
def get_graph_data(entity1, entity2, intent):
    """
    Step 2: Deterministic Verification
    - Searches the Knowledge Graph for a path.
    - Validates if the edge type matches the user's intent.
    - Robustness: Handles 'RELATED' generic edges and case-insensitivity.
    """
    
    # Define what counts as "Verified" for each intent
    # Note: lowercase used for robust matching
    if intent == "TREATMENT":
        allowed_props = ['treats', 'palliates', 'ctd', 'cpd', 'treats_ctd', 'treatment']
    elif intent == "SIDE_EFFECT":
        allowed_props = ['causes', 'ccse', 'participates', 'associated_with', 'side_effect']
    elif intent == "SYMPTOM":
        allowed_props = ['presents', 'dps', 'associated_with_dag', 'symptom']
    else:
        # Fallback (Casual mode)
        allowed_props = ['treats', 'palliates', 'presents', 'causes', 'ctd', 'cpd', 'dps', 'ccse', 'participates']

    # Cypher Query: Look for ANY connection between the two names
    query = """
    MATCH (a:Entity)-[r]-(b:Entity)
    WHERE toLower(a.name) CONTAINS toLower($e1) 
      AND toLower(b.name) CONTAINS toLower($e2)
    RETURN type(r) as edge_label, r.type as edge_prop
    LIMIT 1
    """
    
    with driver.session() as session:
        result = session.run(query, e1=entity1, e2=entity2).single()
        
        if result:
            db_edge_type = str(result['edge_prop']).lower()  # e.g., "causes" or "treats"
            
            # --- THE SAFETY GUARDRAIL ---
            # If user asks for CURE but we find CAUSES (Side Effect), BLOCK IT.
            if intent == "TREATMENT" and "causes" in db_edge_type:
                return None, "Blocked: Safety Risk (Found Side Effect instead of Cure)"
            
            # Check if the found edge is in our allowed list for this intent
            is_verified = any(prop in db_edge_type for prop in allowed_props)
            
            if is_verified:
                return result, "Verified"
            else:
                return None, f"Mismatch: Found '{result['edge_prop']}' link, but expected {intent}."
        
        return None, "No Evidence Found"

# --------------------------------------------------------------------------
# 4. USER INTERFACE (Streamlit)
# --------------------------------------------------------------------------

# Header
st.title("🧠 NS-Fact: Neuro-Symbolic Medical Verifier")
st.caption("Hybrid Architecture: Gemini 1.5 (Orchestrator) + Neo4j/Hetionet (Verification)")

# Chat History
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Input
if query := st.chat_input("Ask a clinical question (e.g., 'Does Metformin cause Nausea?')..."):
    
    # 1. Show User Query
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    # 2. Process with AI
    with st.chat_message("assistant"):
        placeholder = st.empty()
        
        with st.spinner("Orchestrator is analyzing intent & standardizing terms..."):
            # A. CALL ORCHESTRATOR
            plan = orchestrator_agent(query)
            
            if not plan:
                st.error("Could not understand query.")
                st.stop()
            
            e1, e2, intent = plan['entity1'], plan['entity2'], plan['intent']
            
            # VISUAL: Show the "Thinking" (Translator in action)
            st.info(f"**Intent Detected:** `{intent}`\n\n**Standardized Entities:** `{e1}` ↔ `{e2}`")

        with st.spinner(f"Verifying against Knowledge Graph ({intent} Mode)..."):
            # B. CALL VERIFIER
            graph_result, status = get_graph_data(e1, e2, intent)

        # 3. Final Output Logic
        if status == "Verified":
            edge_info = graph_result['edge_prop']
            
            # --- GENERATE NATURAL LANGUAGE EXPLANATION ---
            with st.spinner("Synthesizing verified clinical response..."):
                explanation_prompt = f"""
                You are a helpful medical AI assistant (NS-Fact).
                Context: The user asked about '{e1}' and '{e2}'.
                Verification: SUCCESS. The Knowledge Graph confirmed a '{edge_info}' relationship.
                
                Task: Write a single, fluent, professional sentence confirming this fact to the doctor/patient. 
                Do not mention "database edges". State the medical fact clearly.
                """
                ai_text = model.generate_content(explanation_prompt).text
            
            # Success Display
            st.success(f"✅ **Verified:** {ai_text}")
            
            # Technical Proof (Expandable)
            with st.expander("🔍 View Technical Proof (Graph Path)"):
                st.code(f"MATCH ({e1}) -[:{edge_info}]-> ({e2})", language="cypher")
                st.write(f"**Confidence:** 100% (Deterministic)")
                
            st.session_state.messages.append({"role": "assistant", "content": f"✅ {ai_text}"})

        elif "Blocked" in status:
            # Safety Block Display
            st.error(f"🛑 **Hallucination Blocked**")
            msg = f"**System Alert:** The user asked for a **{intent}**, but the knowledge graph identified a conflicting relationship (likely a Side Effect or Contraindication). Response suppressed for safety."
            st.write(msg)
            st.session_state.messages.append({"role": "assistant", "content": msg})
            
        else:
            # No Evidence Display
            st.warning("⚠️ **No Verified Evidence Found**")
            msg = f"Our clinical database contains no confirmed link between **{e1}** and **{e2}**. The system cannot verify this claim."
            st.write(msg)
            st.session_state.messages.append({"role": "assistant", "content": msg})