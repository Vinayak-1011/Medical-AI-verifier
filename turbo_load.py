import os
import json
import bz2
import time
from neo4j import GraphDatabase
from dotenv import load_dotenv
from tqdm import tqdm

# 1. CONFIGURATION
load_dotenv()
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))
FILENAME = "hetionet.json.bz2"
BATCH_SIZE = 5000  # Increased for speed

def seed_database():
    if not os.path.exists(FILENAME):
        print("❌ Error: File not found.")
        return

    print("📦 Reading and Parsing JSON (1-2 mins)...")
    with bz2.open(FILENAME, "rt") as f:
        data = json.load(f)

    driver = GraphDatabase.driver(URI, auth=AUTH)
    
    with driver.session() as session:
        # A. WIPE & PREPARE
        print("🧹 Wiping database...")
        session.run("MATCH (n) DETACH DELETE n")
        
        # B. CREATE INDEX (The Speed Fix)
        print("⚡ Creating Indexes for high-speed lookup...")
        # This ensures looking up "DB00123" is instant
        session.run("CREATE INDEX entity_id IF NOT EXISTS FOR (n:Entity) ON (n.id)")
        
        # C. NODES
        print(f"🌱 Importing {len(data['nodes'])} Nodes...")
        node_batch = []
        for node in tqdm(data['nodes'], desc="Nodes"):
            node_batch.append({
                "id": node['identifier'],
                "name": node['name'].replace("'", ""),
                "kind": node['kind']
            })
            
            if len(node_batch) >= BATCH_SIZE:
                session.run("""
                UNWIND $batch AS row
                CREATE (n:Entity {id: row.id, name: row.name, kind: row.kind})
                """, batch=node_batch)
                node_batch = []
        
        if node_batch: # Flush remaining
            session.run("""
            UNWIND $batch AS row
            CREATE (n:Entity {id: row.id, name: row.name, kind: row.kind})
            """, batch=node_batch)

        # D. EDGES
        print(f"🔗 Importing {len(data['edges'])} Relationships...")
        edge_batch = []
        for edge in tqdm(data['edges'], desc="Edges"):
            source_raw = edge['source_id']
            target_raw = edge['target_id']
            
            # Extract ID from list safely
            s_id = source_raw[1] if isinstance(source_raw, list) else source_raw
            t_id = target_raw[1] if isinstance(target_raw, list) else target_raw
            
            edge_batch.append({
                "source": s_id,
                "target": t_id,
                "type": edge['kind']
            })
            
            if len(edge_batch) >= BATCH_SIZE:
                # Optimized query: Uses the INDEX to find nodes instantly
                session.run("""
                UNWIND $batch AS row
                MATCH (s:Entity {id: row.source})
                MATCH (t:Entity {id: row.target})
                CREATE (s)-[:RELATED {type: row.type}]->(t)
                """, batch=edge_batch)
                edge_batch = []

        if edge_batch: # Flush remaining
            session.run("""
            UNWIND $batch AS row
            MATCH (s:Entity {id: row.source})
            MATCH (t:Entity {id: row.target})
            CREATE (s)-[:RELATED {type: row.type}]->(t)
            """, batch=edge_batch)

    driver.close()
    print("✅ FULL IMPORT COMPLETE.")

if __name__ == "__main__":
    seed_database()
