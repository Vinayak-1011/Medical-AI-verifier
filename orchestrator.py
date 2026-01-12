import os
import sys
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from neo4j import GraphDatabase

# 1. Load Environment Variables (Your keys)
load_dotenv()

# Check if keys are loaded
if not os.getenv("GOOGLE_API_KEY"):
    print("❌ Error: GOOGLE_API_KEY not found. Did you save your .env file?")
    sys.exit(1)

# 2. Initialize Gemini (The Brain)
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)

# 3. Initialize Neo4j Connection (The Knowledge Base)
try:
    driver = GraphDatabase.driver(
        os.getenv("NEO4J_URI"),
        auth=(os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))
    )
    driver.verify_connectivity()
    print("✅ System Status: Online (Connected to MedicalGraph)")
except Exception as e:
    print(f"❌ System Status: Offline (Neo4j Connection Failed: {e})")
    sys.exit(1)

# 4. Define the Orchestrator Logic
# This prompt forces the AI to classify the query type [cite: 9]
route_prompt = ChatPromptTemplate.from_template(
    """
    You are the Orchestrator Agent for a Neuro-Symbolic Medical System.
    Analyze the user's input and classify it into exactly one of these categories:
    
    1. "CASUAL": Greetings, general knowledge, or non-medical chat.
    2. "MEDICAL_CRITICAL": Questions about symptoms, diseases, drugs, or treatments.
    
    Return ONLY the category name. Do not explain.
    
    User Input: {input}
    """
)

chain = route_prompt | llm

def process_query(user_input):
    print(f"\n👤 User: {user_input}")
    
    # Step 1: Routing (The "Orchestrator")
    category = chain.invoke({"input": user_input}).content.strip()
    print(f"🤖 Orchestrator Decision: [{category}]")
    
    if category == "MEDICAL_CRITICAL":
        # In the future, this is where we trigger the Knowledge Graph check [cite: 10]
        print("   -> ⚠️  High-Stakes Query Detected.")
        print("   -> 🛡️  Routing to Symbolic Verification Engine (Neo4j)...")
        # Placeholder for Phase 2 Logic Extraction
        return "System is verifying your clinical query against the Knowledge Graph..."
        
    else:
        # Casual chat bypasses the heavy verification
        print("   -> 💬  Standard Query Detected.")
        return llm.invoke(user_input).content

# 5. Run a Quick Test
if __name__ == "__main__":
    # Test 1: Casual
    process_query("Hello, who are you?")
    
    # Test 2: Medical
    process_query("I have a high fever and a dry cough. Should I take antibiotics?")
    
    # Close database connection
    driver.close()