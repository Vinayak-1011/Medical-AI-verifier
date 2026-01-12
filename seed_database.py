import os
import sys
from dotenv import load_dotenv
from neo4j import GraphDatabase

# 1. Load Environment Variables
load_dotenv()

URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

def seed_data():
    driver = GraphDatabase.driver(URI, auth=AUTH)
    
    print("🏥 Connecting to MedicalGraph...")
    try:
        driver.verify_connectivity()
        print("✅ Connected!")
    except Exception as e:
        print(f"❌ Connection Failed: {e}")
        return

    # THE MEDICAL KNOWLEDGE TO INJECT
    # We use "MERGE" so we don't create duplicates if you run this twice.
    cypher_query = """
    // 1. Define Diseases
    MERGE (flu:Disease {name: "Influenza"})
    MERGE (covid:Disease {name: "COVID-19"})

    // 2. Define Symptoms
    MERGE (fever:Symptom {name: "High Fever"})
    MERGE (cough:Symptom {name: "Dry Cough"})
    MERGE (fatigue:Symptom {name: "Fatigue"})

    // 3. Define Drugs
    MERGE (tamiflu:Drug {name: "Tamiflu"})
    MERGE (aspirin:Drug {name: "Aspirin"})

    // 4. Define Medical Rules (Relationships)
    // "Flu causes Fever and Cough"
    MERGE (flu)-[:PRESENTS_WITH]->(fever)
    MERGE (flu)-[:PRESENTS_WITH]->(cough)
    
    // "Covid causes Fever, Cough, and Fatigue"
    MERGE (covid)-[:PRESENTS_WITH]->(fever)
    MERGE (covid)-[:PRESENTS_WITH]->(cough)
    MERGE (covid)-[:PRESENTS_WITH]->(fatigue)

    // "Tamiflu treats Flu"
    MERGE (flu)-[:TREATED_WITH]->(tamiflu)

    // SAFETY RULE: "Aspirin causes bleeding risk" (Simplified for demo)
    MERGE (aspirin)-[:HAS_RISK]->(:SideEffect {name: "Bleeding"})
    """

    with driver.session() as session:
        session.run(cypher_query)
        print("💉 Knowledge Injection Complete!")
        print("   - Added Diseases: Flu, Covid")
        print("   - Added Drugs: Tamiflu, Aspirin")
        print("   - Added Rules: Symptoms and Treatments linked.")

    driver.close()

if __name__ == "__main__":
    seed_data()