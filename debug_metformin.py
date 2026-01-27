import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

def inspect_metformin():
    driver = GraphDatabase.driver(URI, auth=AUTH)
    with driver.session() as session:
        print("\n🔍 CHECKING METFORMIN CONNECTIONS...")
        
        # 1. Does Nausea exist?
        nausea_check = session.run("MATCH (n:Entity) WHERE n.name =~ '(?i)Nausea' RETURN n.name, n.kind").data()
        print(f"   Nodes matching 'Nausea': {nausea_check}")

        # 2. What does Metformin connect to?
        query = """
        MATCH (m:Entity {name: 'Metformin'})-[r]-(t:Entity)
        WHERE t.name CONTAINS 'Nausea'
        RETURN type(r) as label, r.type as property_type, t.name as target
        """
        results = session.run(query).data()
        
        if results:
            print(f"   ✅ FOUND CONNECTIONS: {len(results)}")
            for res in results:
                print(f"      - Edge Label: {res['label']}")
                print(f"      - Edge Property: {res['property_type']}") # THIS IS THE KEY
                print(f"      - Target: {res['target']}")
        else:
            print("   ❌ NO DIRECT CONNECTION FOUND.")
            print("      (This means we might need a multi-hop check or name normalization)")

    driver.close()

if __name__ == "__main__":
    inspect_metformin()
