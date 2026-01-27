import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

def check_edge_types():
    driver = GraphDatabase.driver(URI, auth=AUTH)
    with driver.session() as session:
        # 1. Count Total Edges
        count = session.run("MATCH ()-[r]->() RETURN count(r) as c").single()['c']
        print(f"📉 Total Connections in DB: {count}")
        
        # 2. See what Types exist
        print("\n🔍 Existing Edge Types:")
        types = session.run("MATCH ()-[r]->() RETURN type(r) as t, count(r) as c ORDER BY c DESC LIMIT 10")
        found_strict = False
        for record in types:
            r_type = record['t']
            count = record['c']
            print(f"   - {r_type}: {count}")
            if r_type in ['treats', 'palliates', 'CtD', 'CpD', 'TREATS_CtD']:
                found_strict = True
        
        print("-" * 30)
        if found_strict:
            print("✅ GOOD NEWS: You have treatment edges! We just need to sync the scripts.")
        else:
            print("⚠️ BAD NEWS: No treatment edges found. We might need to use 'presents' or 'causes' as the strict test.")

    driver.close()

if __name__ == "__main__":
    check_edge_types()