import os
import json
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from neo4j import GraphDatabase

# 1. SETUP
load_dotenv()
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

# 2. THE ORCHESTRATOR (The Bouncer)
# Decides if the query is "Medical" or "Casual"
orchestrator_prompt = ChatPromptTemplate.from_template(
    """
    Classify this user input into exactly one category: "CASUAL" or "MEDICAL".
    Return ONLY the category name.
    User Input: {input}
    """
)
orchestrator_chain = orchestrator_prompt | llm

# 3. THE EXTRACTOR (The Translator)
# Turns "Does Flu cause Fever?" into {"disease": "Influenza", "symptom": "High Fever"}
# We force it to map to our known database names for this demo.
extractor_prompt = ChatPromptTemplate.from_template(
    """
    Extract the medical entities from the user input.
    Map them to these EXACT standard names if possible:
    - Diseases: "Influenza", "COVID-19"
    - Symptoms: "High Fever", "Dry Cough", "Fatigue"
    
    Return ONLY valid JSON like: {{"disease": "Influenza", "symptom": "High Fever"}}
    If you can't map it, return: {{"error": "Unknown entities"}}
    
    User Input: {input}
    """
)
extractor_chain = extractor_prompt | llm

# 4. THE VERIFIER (The Senior Consultant)
def verify_in_graph(disease, symptom):
    driver = GraphDatabase.driver(URI, auth=AUTH)
    query = """
    MATCH (d:Disease {name: $d})-[:PRESENTS_WITH]->(s:Symptom {name: $s})
    RETURN d, s
    """
    with driver.session() as session:
        result = session.run(query, d=disease, s=symptom).single()
    driver.close()
    return result is not None

# 5. MAIN SYSTEM LOOP
def run_ns_fact():
    print("\n🤖 NS-FACT SYSTEM ONLINE. (Type 'quit' to exit)")
    print("------------------------------------------------")
    
    while True:
        user_input = input("\n👤 User: ")
        if user_input.lower() in ['quit', 'exit']:
            break
            
        # STEP 1: Route
        category = orchestrator_chain.invoke({"input": user_input}).content.strip()
        
        if category == "CASUAL":
            # Fast Path (Just Chat)
            print(f"🤖 AI (Casual): {llm.invoke(user_input).content}")
            
        elif category == "MEDICAL":
            print("   ⚠️  High-Stakes Query Detected. Verifying...")
            
            # STEP 2: Extract
            try:
                extraction_json = extractor_chain.invoke({"input": user_input}).content.strip()
                # Clean up json string if LLM adds backticks
                extraction_json = extraction_json.replace("```json", "").replace("```", "")
                data = json.loads(extraction_json)
                
                if "error" in data:
                    print("   ❌ System: I cannot verify this. My database is limited.")
                    continue
                    
                disease = data.get("disease")
                symptom = data.get("symptom")
                
                # STEP 3: Verify
                print(f"   🔍 Checking Knowledge Graph: Does {disease} cause {symptom}?")
                is_true = verify_in_graph(disease, symptom)
                
                if is_true:
                    print(f"   ✅ VERIFIED: Yes! My clinical database confirms that {disease} presents with {symptom}.")
                else:
                    print(f"   🛑 BLOCKED: My database does NOT see a link between {disease} and {symptom}. This might be a hallucination.")
                    
            except Exception as e:
                print(f"   ❌ Error processing medical logic: {e}")

if __name__ == "__main__":
    run_ns_fact()