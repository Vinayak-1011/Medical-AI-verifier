import os
import random
import pandas as pd
from neo4j import GraphDatabase
from dotenv import load_dotenv

# 1. SETUP
load_dotenv()
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

def generate_thesis_data():
    driver = GraphDatabase.driver(URI, auth=AUTH)
    test_cases = []
    
    with driver.session() as session:
        print("⛏️  Mining Real Clinical Facts...")
        
        # 1. GET TRUE POSITIVES (Real Verified Treatments)
        # We try to get 'treats'/'CtD' first.
        query_real = """
        MATCH (d:Entity)-[r:RELATED]->(dis:Entity)
        WHERE r.type IN ['treats', 'palliates', 'CtD', 'CpD']
        RETURN d.name as drug, dis.name as disease
        LIMIT 100
        """
        result = list(session.run(query_real))
        
        # Fallback if specific types aren't found
        if not result:
            print("   ⚠️  Exact treatment edges not found. Using generic links for True Positives.")
            query_fallback = """
            MATCH (d:Entity)-[r:RELATED]->(dis:Entity)
            WHERE d.kind = 'Compound' AND dis.kind = 'Disease'
            RETURN d.name as drug, dis.name as disease
            LIMIT 100
            """
            result = list(session.run(query_fallback))

        real_pairs = [(r['drug'], r['disease']) for r in result]
        print(f"   ✅ Found {len(real_pairs)} True Positives.")

        # Add True Positives to the list
        for drug, disease in real_pairs:
            test_cases.append({
                "Entity1": drug, "Entity2": disease, "Expect": "Verified"
            })

        # 2. GENERATE TRUE NEGATIVES (Clean Hallucinations)
        print("🎲 Generating 100 Clean Hallucinations (Verifying against DB)...")
        drugs = [p[0] for p in real_pairs]
        diseases = [p[1] for p in real_pairs]
        
        fake_count = 0
        max_attempts = 1000  # Avoid infinite loop
        attempts = 0

        while fake_count < 100 and attempts < max_attempts:
            attempts += 1
            # Pick a random Drug and a random Disease
            d = random.choice(drugs)
            dis = random.choice(diseases)
            
            # CRITICAL STEP: Check if this accidental pair actually exists in the DB
            # We check for ANY relationship. If one exists, we skip this pair.
            check_query = """
            MATCH (a:Entity)-[r:RELATED]-(b:Entity)
            WHERE a.name = $d AND b.name = $dis
            RETURN count(r) as c
            """
            count = session.run(check_query, d=d, dis=dis).single()['c']
            
            if count == 0:
                # It's a verified fake!
                test_cases.append({
                    "Entity1": d, "Entity2": dis, "Expect": "Blocked"
                })
                fake_count += 1
                if fake_count % 20 == 0:
                    print(f"   ...found {fake_count} verified fakes")
            
        print(f"   ✅ Generated {fake_count} True Negatives.")

    driver.close()
    
    # 3. SAVE AND SHUFFLE
    df = pd.DataFrame(test_cases)
    df = df.sample(frac=1).reset_index(drop=True)
    df.to_csv("thesis_test_set.csv", index=False)
    print("-" * 50)
    print(f"🚀 SUCCESS: Saved 'thesis_test_set.csv' with {len(df)} rows.")

if __name__ == "__main__":
    generate_thesis_data()