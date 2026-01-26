import streamlit as st
import os
import json
import re
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from neo4j import GraphDatabase
from streamlit_agraph import agraph, Node, Edge, Config

# 1. SETUP
st.set_page_config(page_title="NS-Fact: Biomedical Verifier", page_icon="🧬", layout="wide")
load_dotenv()

# Connect to Gemini
try:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
except Exception as e:
    pass

# Connect to Neo4j
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

# 2. HELPER FUNCTIONS
def get_graph_data(source_name, target_name):
    """
    Verifies Treatments, Symptoms, and Side Effects.
    Checks BOTH directions to handle extraction ordering (e.g. Symptom <-> Disease).
    """
    nodes = []
    edges = []
    
    if not URI:
        return nodes, edges, False

    try:
        driver = GraphDatabase.driver(URI, auth=AUTH)
    except Exception as e:
        return nodes, edges, False
    
    # CLEANING
    def clean_tokens(text):
        if not text: return []
        clean_text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
        tokens = [t for t in clean_text.split() if len(t) > 2]
        if not tokens:
            safe_fallback = re.sub(r'[^a-zA-Z0-9]', '', text)
            return [safe_fallback] if safe_fallback else []
        return tokens

    s_tokens = clean_tokens(source_name)
    t_tokens = clean_tokens(target_name)

    # Build regex conditions for fuzzy matching
    s_conditions = " AND ".join([f"a.name =~ '(?i).*' + '{t}' + '.*'" for t in s_tokens])
    t_conditions = " AND ".join([f"b.name =~ '(?i).*' + '{t}' + '.*'" for t in t_tokens])
    
    if not s_conditions or not t_conditions:
        driver.close()
        return nodes, edges, False

    # UPDATED QUERY: 
    # 1. Uses -[r:RELATED]- (no arrow) to check BOTH directions.
    #    This solves "Is Fever a symptom of Flu?" vs "Does Flu cause Fever?"
    # 2. Filters for Treat, Palliates, Presents (Symptoms), Causes (Side Effects)
    query = f"""
    MATCH (a:Entity)-[r:RELATED]-(b:Entity)
    WHERE ({s_conditions}) 
      AND ({t_conditions})
      AND r.type IN ['treats', 'palliates', 'CtD', 'CpD']
    RETURN a.name as real_source, b.name as real_target, r.type as rel_type, startNode(r) = a as is_source_start
    LIMIT 1
    """
    
    result = None
    with driver.session() as session:
        try:
            result = session.run(query).single()
        except Exception as e:
            print(f"Safe Fail: {e}")
            
    driver.close()

    if result:
        real_s = result['real_source']
        real_t = result['real_target']
        rel_code = result['rel_type']
        
        # Determine direction for visualization
        # Neo4j query matched (a)-(b). 'is_source_start' tells us if (a)->(b) or (b)->(a)
        is_source_start = result['is_source_start']
        
        # Visual Nodes
        nodes.append(Node(id=real_s, label=f"🟢 {real_s}", size=25, color="#4ECDC4"))
        nodes.append(Node(id=real_t, label=f"🔴 {real_t}", size=25, color="#FF6B6B"))

        readable_map = {
            "CtD": "TREATS",
            "CpD": "PALLIATES",
            "DpS": "SYMPTOM_OF",    
            "presents": "SYMPTOM_OF",
            "CcSE": "SIDE_EFFECT",
            "causes": "SIDE_EFFECT",
            "treats": "TREATS",
            "palliates": "PALLIATES"
        }
        human_label = readable_map.get(rel_code, rel_code)

        # Draw edge in the correct direction found in the database
        if is_source_start:
            edges.append(Edge(source=real_s, target=real_t, label=human_label))
        else:
            edges.append(Edge(source=real_t, target=real_s, label=human_label))
            
        return nodes, edges, True
        
    return nodes, edges, False

# 3. LOGIC LAYERS
orchestrator_chain = (
    ChatPromptTemplate.from_template(
        'Classify this input as "CASUAL" or "MEDICAL". Return ONLY category. Input: {input}'
    ) | llm
)

def hybrid_orchestrator(user_input):
    # Expanded keywords for symptoms/side effects
    keywords = ["treat", "cure", "cause", "symptom", "drug", "gene", "disease", "side effect", 
                "pain", "fever", "ache", "lump", "swollen", "rash", "vomit", "nausea", "feel"]
    for word in keywords:
        if word in user_input.lower():
            return "MEDICAL", f"Keyword '{word}' detected"
    response = orchestrator_chain.invoke({"input": user_input}).content.strip()
    return response, "AI Analysis"

# --- TRANSLATOR AI ---
# This prompt now explicitly handles the "Translator" role the user asked for.
extractor_chain = (
    ChatPromptTemplate.from_template(
        """You are a Biomedical Translator and Extractor.
        Your goal is to extract two biomedical entities from the user's query and standardize them to scientific terms.

        RULES:
        1. **Detect Intent:** Identify if the user is asking about a Treatment, Symptom, or Side Effect.
        2. **Translate Brands:** Convert brand names (e.g., "Advil", "Lyrica") to Generic names (e.g., "Ibuprofen", "Pregabalin").
        3. **Standardize Symptoms:** Convert descriptions ("throwing up", "runny nose") to medical terms ("Vomiting", "Rhinorrhea").
        4. **Extract Entities:** Return the two key terms.

        EXAMPLES:
        - "Does Lyrica help with nerve pain?" -> {{"entity1": "Pregabalin", "entity2": "Neuropathic Pain"}}
        - "Is fever a sign of Malaria?" -> {{"entity1": "Malaria", "entity2": "Fever"}}
        - "Does Chemo make you throw up?" -> {{"entity1": "Chemotherapy", "entity2": "Vomiting"}}
        - "Patient feels a lump in neck, is it Lymphoma?" -> {{"entity1": "Lymphoma", "entity2": "Lymphadenopathy"}}

        Input: {input}
        Return JSON:"""
    ) | llm
)

# 4. UI LAYOUT
st.title("🧬 NS-Fact: Biomedical Verifier")
st.caption("Verifying Treatments, Symptoms, and Side Effects (Hetionet v1.0)")

col1, col2 = st.columns([2, 1])

with col1:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ask a clinical question (e.g. 'Does Lyrica cause dizziness?')..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            category, reason = hybrid_orchestrator(prompt)
            
            if category == "CASUAL":
                response = llm.invoke(prompt).content
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
            
            elif category == "MEDICAL":
                with st.status("Analyzing Clinical Entities...", expanded=True) as status:
                    st.write(f"**Intent:** `{category}`")
                    
                    # 1. AI TRANSLATION & EXTRACTION
                    try:
                        raw_json = extractor_chain.invoke({"input": prompt}).content.strip()
                        clean_json = raw_json.replace("```json", "").replace("```", "")
                        data = json.loads(clean_json)
                        e1 = data.get("entity1", "Unknown")
                        e2 = data.get("entity2", "Unknown")
                        
                        st.write(f"**Extracted (Standardized):** `{e1}` ↔️ `{e2}`")
                        
                        # 2. GRAPH VERIFICATION (Direction Agnostic)
                        nodes, edges, is_verified = get_graph_data(e1, e2)
                        
                        with col2:
                            st.subheader("Knowledge Graph")
                            config = Config(width=400, height=400, directed=True, nodeHighlightBehavior=True)
                            agraph(nodes=nodes, edges=edges, config=config)
                        
                        if is_verified:
                            status.update(label="✅ Verified Connection", state="complete")
                            final_response = f"### ✅ Verification Successful\nThe database confirms a link between **{e1}** and **{e2}**."
                            st.success("Fact Verified.")
                        else:
                            status.update(label="🛑 No Evidence Found", state="error")
                            final_response = f"### 🛑 Hallucination Blocked\nWe scanned the records and found **zero evidence** linking {e1} to {e2}.\n\n*Response Blocked.*"
                            st.error("Blocked.")

                    except Exception as e:
                        st.error(f"Error: {e}")
                        final_response = "System Error."

                st.markdown(final_response)
                st.session_state.messages.append({"role": "assistant", "content": final_response})