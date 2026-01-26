import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()
URI = os.getenv("NEO4J_URI")
AUTH = (os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD"))

def check_connection(drug, disease):
    driver = GraphDatabase.driver(URI, auth=AUTH)
    with driver.session() as session:
        print(f"\n🔎 DIAGNOSING: {drug} ↔️ {disease}")
        
        # 1. Check if Nodes Exist (Fuzzy Search)
        print("   Nodes found in DB:")
        q_nodes = """
        MATCH (n:Entity) 
        WHERE n.name =~ '(?i).*' + $term + '.*' 
        RETURN n.name, n.kind LIMIT 3
        """
        d_nodes = session.run(q_nodes, term=drug).data()
        dis_nodes = session.run(q_nodes, term=disease).data()
        
        if not d_nodes: print(f"      ❌ Drug '{drug}' NOT FOUND")
        else:           print(f"      ✅ Drug: {[n['n.name'] for n in d_nodes]}")
        
        if not dis_nodes: print(f"      ❌ Disease '{disease}' NOT FOUND")
        else:             print(f"      ✅ Disease: {[n['n.name'] for n in dis_nodes]}")

        # 2. Check for ANY Connection
        q_edge = """
        MATCH (a:Entity)-[r:RELATED]->(b:Entity)
        WHERE a.name =~ '(?i).*' + $d + '.*' AND b.name =~ '(?i).*' + $dis + '.*'
        RETURN a.name, type(r), r.type, b.name LIMIT 5
        """
        edges = session.run(q_edge, d=drug, dis=disease).data()
        
        if edges:
            print(f"   ⚠️ CONNECTION FOUND (But maybe wrong type?):")
            for e in edges:
                print(f"      {e['a.name']} --[{e['r.type']}]--> {e['b.name']}")
        else:
            print("   🛑 NO CONNECTION FOUND (Graph says they are unrelated)")

    driver.close()

# TEST THE FAILURES
failures = [
    ("Sildenafil", "Influenza"),      # False Positive (Why verified?)
    ("Acetaminophen", "HIV"),         # False Positive (Why verified?)
    ("Amoxicillin", "Pneumonia"),     # False Negative (Why blocked?)
    ("Digoxin", "Heart Failure"),     # False Negative
    ("Clopidogrel", "Myocardial"),    # False Negative
]

if __name__ == "__main__":
    for d, dis in failures:
        check_connection(d, dis)
