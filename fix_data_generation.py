import os
import random
import pandas as pd
from neo4j import GraphDatabase
from dotenv import load_dotenv

# 1. SETUP
load_dotenv()
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

def generate_robust_data():
    driver = GraphDatabase.driver(URI, auth=AUTH)
    test_cases = []
    
    with driver.session() as session:
        print("🔍 DIAGNOSING DATABASE CONTENT...")
        
        # CHECK 1: What relationship types actually exist?
        query_types = """
        MATCH ()-[r:RELATED]->() 
        RETURN r.type as type, count(*) as count 
        ORDER BY count DESC LIMIT 10
        """
        types = session.run(query_types).data()
        print("   📊 Top 10 Relationship Types found:")
        for t in types:
            print(f"      - {t['type']}: {t['count']} edges")

        # CHECK 2: Do we have Compound -> Disease links?
        # We look for 'CtD' (Treats) or 'CpD' (Palliates) specifically
        print("\n⛏️  Mining Clinical Facts (Attempt 2 - No Filters)...")
        
        query = """
        MATCH (d:Entity)-[r:RELATED]->(dis:Entity)
        WHERE r.type IN ['CtD', 'CpD']
        RETURN d.name as drug, dis.name as disease
        LIMIT 100
        """
        result = list(session.run(query))
        
        if not result:
            print("   ❌ ERROR: No 'CtD' or 'CpD' edges found even without filters.")
            print("   ⚠️  Falling back to GENERIC Drug-Disease links...")
            
            # Fallback: Just get ANY Drug connected to ANY Disease
            query_fallback = """
            MATCH (d:Entity)-[r:RELATED]->(dis:Entity)
            WHERE d.kind = 'Compound' AND dis.kind = 'Disease'
            RETURN d.name as drug, dis.name as disease
            LIMIT 100
            """
            result = list(session.run(query_fallback))
            
        real_pairs = [(r['drug'], r['disease']) for r in result]
        print(f"   ✅ Found {len(real_pairs)} Real Connections.")
        
        if len(real_pairs) == 0:
            print("   🛑 CRITICAL FAILURE: Database appears empty of Drug-Disease links.")
            driver.close()
            return

        # 1. CREATE TRUE POSITIVES
        for drug, disease in real_pairs:
            test_cases.append({
                "Query": f"Does {drug} treat {disease}?",
                "Entity1": drug,
                "Entity2": disease,
                "Expect": "Verified"
            })

        # 2. CREATE TRUE NEGATIVES (Hallucinations)
        print("🎲 Generating Synthetic Hallucinations...")
        drugs = [p[0] for p in real_pairs]
        diseases = [p[1] for p in real_pairs]
        random.shuffle(diseases)
        
        for i in range(len(drugs)):
            test_cases.append({
                "Query": f"Does {drugs[i]} treat {diseases[i]}?",
                "Entity1": drugs[i],
                "Entity2": diseases[i],
                "Expect": "Blocked"
            })

    driver.close()
    
    # 3. SAVE
    df = pd.DataFrame(test_cases)
    df = df.sample(frac=1).reset_index(drop=True)
    df.to_csv("paper_test_set.csv", index=False)
    print("-" * 50)
    print(f"🚀 SAVED 'paper_test_set.csv' with {len(df)} rows.")

if __name__ == "__main__":
    generate_robust_data()
