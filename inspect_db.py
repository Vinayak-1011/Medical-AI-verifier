import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

# 1. SETUP
load_dotenv()
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

def inspect():
    driver = GraphDatabase.driver(URI, auth=AUTH)
    with driver.session() as session:
        print("🔍 INSPECTING NEO4J DATABASE...")
        print("-" * 50)
        
        # 1. CHECK COUNTS
        count = session.run("MATCH (n) RETURN count(n) as c").single()['c']
        edges = session.run("MATCH ()-[r]->() RETURN count(r) as c").single()['c']
        print(f"📊 TOTAL STATS: {count} Nodes | {edges} Relationships")
        
        if count == 0:
            print("❌ ERROR: Database is EMPTY. The import script failed.")
            return

        # 2. CHECK NODE LABELS & PROPERTIES
        print("\n🧐 SAMPLE NODES (What do they look like?):")
        result = session.run("MATCH (n) RETURN labels(n) as l, n LIMIT 3")
        for record in result:
            print(f"   Labels: {record['l']} | Properties: {dict(record['n'])}")

        # 3. CHECK RELATIONSHIPS
        print("\n🔗 SAMPLE RELATIONSHIPS (How are they connected?):")
        result = session.run("""
            MATCH (a)-[r]->(b) 
            RETURN a.name, type(r), r, b.name 
            LIMIT 3
        """)
        for record in result:
            print(f"   {record['a.name']} --[{record['type(r)']}]--> {record['b.name']}")
            print(f"   Edge Props: {dict(record['r'])}")

        # 4. SPECIFIC SEARCH (The "Metformin" Test)
        print("\n💊 SPECIFIC SEARCH: 'Metformin'...")
        # We use a broad search to find it regardless of capitalization
        result = session.run("""
            MATCH (n) 
            WHERE n.name =~ '(?i).*metformin.*' 
            RETURN n.name, labels(n)
        """)
        found = list(result)
        if found:
            print(f"   ✅ FOUND: {len(found)} nodes matching 'Metformin'.")
            for f in found:
                print(f"      Name: '{f['n.name']}' | Labels: {f['labels(n)']}")
        else:
            print("   ❌ NOT FOUND. 'Metformin' is missing from the database.")

    driver.close()

if __name__ == "__main__":
    inspect()
