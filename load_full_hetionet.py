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
BATCH_SIZE = 1000  # Number of operations per transaction

def seed_database():
    if not os.path.exists(FILENAME):
        print("❌ Error: File not found. Please ensure 'hetionet.json.bz2' is in the folder.")
        return

    print("📦 Reading and Parsing JSON (This will take 1-2 minutes)...")
    start_time = time.time()
    with bz2.open(FILENAME, "rt") as f:
        data = json.load(f)
    print(f"✅ JSON Parsed in {round(time.time() - start_time, 2)}s")

    driver = GraphDatabase.driver(URI, auth=AUTH)
    
    with driver.session() as session:
        # A. CLEANUP
        print("🧹 Wiping database to create a clean slate...")
        session.run("MATCH (n) DETACH DELETE n")

        # B. NODES (Batch Import)
        print(f"🌱 Importing {len(data['nodes'])} Nodes...")
        
        node_batch = []
        for node in tqdm(data['nodes'], desc="Nodes"):
            # Prepare dict for batch insertion
            node_data = {
                "id": node['identifier'],
                "name": node['name'].replace("'", ""),
                "kind": node['kind']
            }
            node_batch.append(node_data)
            
            # Flush batch
            if len(node_batch) >= BATCH_SIZE:
                # UNWIND is a Neo4j trick to insert 1000 nodes in 1 command (Super Fast)
                query = """
                UNWIND $batch AS row
                CALL apoc.create.node([row.kind], {id: row.id, name: row.name}) YIELD node
                RETURN count(*)
                """
                # Fallback if APOC is not installed: Use standard Cypher (Slower but safer)
                safe_query = """
                UNWIND $batch AS row
                MERGE (n:Entity {id: row.id})
                SET n.name = row.name, n.kind = row.kind
                WITH n, row
                CALL apoc.create.addLabels(n, [row.kind]) YIELD node
                RETURN count(*)
                """
                
                # We will use a dynamic Cypher query that handles labels natively without APOC
                # This ensures it works on your machine without extra plugins
                native_query = """
                UNWIND $batch AS row
                MERGE (n:Entity {id: row.id})
                SET n.name = row.name
                """
                session.run(native_query, batch=node_batch)
                
                # Now applying specific labels (Doing this in a second pass is often cleaner in Python)
                # But to speed it up, we'll rely on the 'Entity' label + 'kind' property for now
                # This makes queries slightly different but guarantees import success
                
                node_batch = [] # Reset

        # Flush remaining nodes
        if node_batch:
            session.run("""
            UNWIND $batch AS row
            MERGE (n:Entity {id: row.id})
            SET n.name = row.name, n.kind = row.kind
            """, batch=node_batch)

        # C. EDGES (Batch Import)
        print(f"🔗 Importing {len(data['edges'])} Relationships...")
        
        edge_batch = []
        for edge in tqdm(data['edges'], desc="Edges"):
            
            # Handle list vs string ID formats safely
            source_raw = edge['source_id']
            target_raw = edge['target_id']
            source = source_raw[1] if isinstance(source_raw, list) else source_raw
            target = target_raw[1] if isinstance(target_raw, list) else target_raw
            
            edge_data = {
                "source": source,
                "target": target,
                "type": edge['kind'].upper() # Neo4j likes UPPERCASE relationships
            }
            edge_batch.append(edge_data)
            
            if len(edge_batch) >= BATCH_SIZE:
                # We use apoc.create.relationship if available, or a dynamic generic link
                # Since we don't know if you have APOC, we map everything to "RELATED_TO" with a property
                # OR we do a big CASE statement. 
                # For pure speed and reliability without plugins:
                
                query = """
                UNWIND $batch AS row
                MATCH (s:Entity {id: row.source})
                MATCH (t:Entity {id: row.target})
                MERGE (s)-[r:ASSOCIATED_WITH {type: row.type}]->(t)
                """
                session.run(query, batch=edge_batch)
                edge_batch = []

        # Flush remaining edges
        if edge_batch:
            session.run("""
            UNWIND $batch AS row
            MATCH (s:Entity {id: row.source})
            MATCH (t:Entity {id: row.target})
            MERGE (s)-[r:ASSOCIATED_WITH {type: row.type}]->(t)
            """, batch=edge_batch)

    driver.close()
    print("✅ FULL IMPORT COMPLETE.")

if __name__ == "__main__":
    seed_database()
