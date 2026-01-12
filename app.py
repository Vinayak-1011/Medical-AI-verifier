import streamlit as st
import os
import json
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from neo4j import GraphDatabase

# 1. SETUP & CONFIG
st.set_page_config(page_title="NS-Fact Demo", page_icon="🏥")
load_dotenv()

# Connect to Gemini
try:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
except Exception as e:
    st.error(f"Error connecting to Gemini: {e}")

# Connect to Neo4j
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

def verify_in_graph(disease, symptom):
    try:
        driver = GraphDatabase.driver(URI, auth=AUTH)
        query = """
        MATCH (d:Disease {name: $d})-[:PRESENTS_WITH]->(s:Symptom {name: $s})
        RETURN d, s
        """
        with driver.session() as session:
            result = session.run(query, d=disease, s=symptom).single()
        driver.close()
        return result is not None
    except Exception as e:
        st.error(f"Database Error: {e}")
        return False

# 2. DEFINING THE AI CHAINS

# --- THE HYBRID ROUTER (New Safety Layer) ---
CRITICAL_KEYWORDS = [
    "pain", "fever", "cough", "bleed", "dose", "drug", "pill", 
    "swallow", "hurt", "ache", "symptom", "disease", "virus", 
    "infection", "doctor", "treatment", "medicine", "flu", "covid"
]

orchestrator_chain = (
    ChatPromptTemplate.from_template(
        """
        Classify this user input into exactly one category: "CASUAL" or "MEDICAL".
        Return ONLY the category name.
        User Input: {input}
        """
    ) | llm
)

def hybrid_orchestrator(user_input):
    """
    Decides intent using TWO layers:
    1. Keyword Check (Fast & Strict)
    2. AI Check (Smart & Contextual)
    """
    # LAYER 1: Strict Keyword Search
    input_lower = user_input.lower()
    for word in CRITICAL_KEYWORDS:
        if word in input_lower:
            # We found a dangerous word! Return immediately.
            return "MEDICAL", f"Keyword '{word}' detected"
            
    # LAYER 2: AI Classification (Gemini)
    # If no keywords found, ask the AI
    response = orchestrator_chain.invoke({"input": user_input}).content.strip()
    return response, "AI Analysis"

# --- ENTITY EXTRACTOR ---
extractor_chain = (
    ChatPromptTemplate.from_template(
        """
        Extract the medical entities from the user input.
        Map them to these EXACT standard names if possible:
        - Diseases: "Influenza", "COVID-19"
        - Symptoms: "High Fever", "Dry Cough", "Fatigue"
        
        Return ONLY valid JSON like: {{"disease": "Influenza", "symptom": "High Fever"}}
        If you can't map it, return: {{"error": "Unknown entities"}}
        
        User Input: {input}
        """
    ) | llm
)

# 3. THE WEB UI LAYOUT
st.title("🛡️ NS-Fact: Medical AI Guardrails")
st.caption("A Neuro-Symbolic System to prevent Medical Hallucinations.")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 4. THE CHAT LOGIC
if prompt := st.chat_input("Ask a medical question (e.g., 'Does Flu cause Fever?')..."):
    # Display user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Process the AI response
    with st.chat_message("assistant"):
        # A. ORCHESTRATOR STEP (Using the Hybrid Function)
        with st.status("🧠 Orchestrator: Analyzing intent...", expanded=True) as status:
            
            # --- NEW: Call the Hybrid Router ---
            category, reason = hybrid_orchestrator(prompt)
            st.write(f"**Intent Detected:** `{category}`")
            st.caption(f"Reason: {reason}")
            
            if category == "CASUAL":
                status.update(label="✅ Intent: Casual", state="complete")
                response = llm.invoke(prompt).content
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
                
            elif category == "MEDICAL":
                status.update(label="⚠️ Intent: Medical (Verifying...)", state="running")
                
                # B. EXTRACTION STEP
                st.write("🔍 Extracting Medical Entities...")
                raw_json = extractor_chain.invoke({"input": prompt}).content.strip()
                clean_json = raw_json.replace("```json", "").replace("```", "")
                
                try:
                    data = json.loads(clean_json)
                    
                    if "error" in data:
                        st.error("❌ Could not map entities to Knowledge Graph.")
                        final_response = "I cannot verify this query because the specific disease or symptom is not in my validated database."
                    else:
                        disease = data.get("disease")
                        symptom = data.get("symptom")
                        st.write(f"**Extracted:** {disease} -> ? -> {symptom}")
                        
                        # C. VERIFICATION STEP
                        is_verified = verify_in_graph(disease, symptom)
                        
                        if is_verified:
                            status.update(label="✅ Verified Logic", state="complete")
                            final_response = f"### ✅ Verified Answer\nYes. According to the **MedicalGraph** database, **{disease}** is clinically proven to present with **{symptom}**."
                            st.success("Fact Verified against Neo4j Database.")
                        else:
                            status.update(label="🛑 Blocked Hallucination", state="error")
                            final_response = f"### 🛑 Safety Intervention\nI have blocked this response. My internal database **does not contain evidence** linking **{disease}** with **{symptom}**."
                            st.error("Logic Mismatch detected. Response intercepted.")
                            
                    st.markdown(final_response)
                    st.session_state.messages.append({"role": "assistant", "content": final_response})
                    
                except Exception as e:
                    st.error(f"System Error: {e}")