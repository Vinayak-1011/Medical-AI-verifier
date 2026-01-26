import os
import json
import bz2
from neo4j import GraphDatabase
from dotenv import load_dotenv
from tqdm import tqdm

# 1. CONFIGURATION
load_dotenv()
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))
FILENAME = "hetionet.json.bz2"

def seed_database():
    if not os.path.exists(FILENAME):
        print("❌ Error: File not found.")
        return

    print("📦 Reading file...")
    with bz2.open(FILENAME, "rt") as f:
        data = json.load(f)

    driver = GraphDatabase.driver(URI, auth=AUTH)
    
    with driver.session() as session:
        # A. NODES (Skipping - you already have 1689!)
        print("✅ Nodes assumed ready (1689 check).")

        # B. EDGES
        print("🔗 Scanning for ANY Drug->Disease connections...")
        edges_created = 0
        
        # DEBUG: Print the available relationship types just so we know what went wrong
        kinds_found = set()

        for edge in tqdm(data['edges'], desc="Processing Edges"):
            # 1. INSPECT THE ENDPOINTS
            # source_id looks like ["Compound", "DB001"]
            # target_id looks like ["Disease", "DOID:123"]
            source_type = edge['source_id'][0]
            target_type = edge['target_id'][0]
            
            kinds_found.add(edge['kind'])

            # 2. THE UNIVERSAL FILTER
            # "If it starts at a Compound and ends at a Disease, we want it."
            if source_type == 'Compound' and target_type == 'Disease':
                
                source_id = edge['source_id'][1]
                target_id = edge['target_id'][1]
                
                # Default to "TREATS" for simplicity in your project
                # (We map everything to TREATS to make the graph traversable)
                query = """
                    MATCH (d:Drug {id: $source}), (dis:Disease {id: $target})
                    MERGE (d)-[:TREATS]->(dis)
                    RETURN count(*) as c
                """
                result = session.run(query, source=source_id, target=target_id)
                if result.single()['c'] > 0:
                    edges_created += 1

    driver.close()
    print("-" * 50)
    print(f"🧐 DEBUG: The edge types found in file were: {kinds_found}")
    print(f"✅ SUCCESS: Created {edges_created} clinical connections.")

if __name__ == "__main__":
    seed_database()