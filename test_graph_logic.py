import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

def verify_medical_claim(disease, symptom):
    driver = GraphDatabase.driver(URI, auth=AUTH)
    
    print(f"\n🔎 VERIFICATION AGENT: Checking if '{disease}' causes '{symptom}'...")
    
    # The Cypher Query (The Logic)
    query = """
    MATCH (d:Disease {name: $disease})-[:PRESENTS_WITH]->(s:Symptom {name: $symptom})
    RETURN d, s
    """
    
    with driver.session() as session:
        result = session.run(query, disease=disease, symptom=symptom).single()
        
        if result:
            print(f"   ✅ VERIFIED: True. {disease} is known to cause {symptom}.")
        else:
            print(f"   ❌ REJECTED: False/Unknown. No link found between {disease} and {symptom}.")

    driver.close()

if __name__ == "__main__":
    # Test 1: A True Fact (Should be Verified)
    verify_medical_claim("Influenza", "High Fever")
    
    # Test 2: A Hallucination (Should be Rejected)
    verify_medical_claim("Influenza", "Fatigue") 
    # Note: We didn't add this link for Flu, only for Covid! 
    # So the system should correctly flag this as "Unknown" or "False" based on its limited brain.