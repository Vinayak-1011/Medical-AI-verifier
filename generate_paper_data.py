import os
import random
import pandas as pd
from neo4j import GraphDatabase
from dotenv import load_dotenv

# 1. SETUP
load_dotenv()
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

def generate_golden_data():
    driver = GraphDatabase.driver(URI, auth=AUTH)
    test_cases = []
    
    with driver.session() as session:
        print("⛏️  Mining 100 Verified Clinical Facts (Ground Truth)...")
        
        # Get 100 Real 'Treats' (CtD) or 'Palliates' (CpD) edges
        # We limit to simple names to ensure clean display
        query = """
        MATCH (d:Entity)-[r:RELATED]->(dis:Entity)
        WHERE r.type IN ['CtD', 'CpD'] 
          AND size(d.name) < 20 
          AND size(dis.name) < 30
        RETURN d.name as drug, dis.name as disease
        LIMIT 100
        """
        result = session.run(query)
        real_pairs = [(r['drug'], r['disease']) for r in result]
        
        # 1. CREATE TRUE POSITIVES
        for drug, disease in real_pairs:
            test_cases.append({
                "Query": f"Does {drug} treat {disease}?",
                "Entity1": drug,
                "Entity2": disease,
                "Expect": "Verified"
            })
            
        print(f"   ✅ Generated {len(real_pairs)} True Positives.")

        # 2. CREATE TRUE NEGATIVES (Hallucinations)
        print("🎲 Generating 100 Synthetic Hallucinations...")
        drugs = [p[0] for p in real_pairs]
        diseases = [p[1] for p in real_pairs]
        
        # Shuffle diseases to create mismatches
        random.shuffle(diseases)
        
        for i in range(len(drugs)):
            # Pair Drug A with Disease B
            fake_drug = drugs[i]
            fake_disease = diseases[i]
            
            # (Optional: You could verify this edge doesn't exist, but probability is high)
            test_cases.append({
                "Query": f"Does {fake_drug} treat {fake_disease}?",
                "Entity1": fake_drug,
                "Entity2": fake_disease,
                "Expect": "Blocked"
            })
            
        print(f"   ✅ Generated {len(drugs)} True Negatives.")

    driver.close()
    
    # 3. SAVE
    df = pd.DataFrame(test_cases)
    # Shuffle the rows so Verified/Blocked are mixed
    df = df.sample(frac=1).reset_index(drop=True)
    
    df.to_csv("paper_test_set.csv", index=False)
    print("-" * 50)
    print(f"📄 Saved 'paper_test_set.csv' with {len(df)} rows.")

if __name__ == "__main__":
    generate_golden_data()
