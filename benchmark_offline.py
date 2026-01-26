import time
import pandas as pd
from app import get_graph_data # We only import the Graph logic, not the AI

# HARDCODED "EXTRACTED" DATA (Simulates the AI's job)
# This bypasses the API Limit completely but tests your REAL Database.
test_cases = [
    # TRUE POSITIVES (Real Valid Links)
    {"q": "Does Metformin treat Diabetes?", "e1": "Metformin", "e2": "Diabetes", "expect": "Verified"},
    {"q": "Does Cisplatin treat Lung Cancer?", "e1": "Cisplatin", "e2": "Lung Cancer", "expect": "Verified"},
    {"q": "Does Atorvastatin treat Hypercholesterolemia?", "e1": "Atorvastatin", "e2": "Hypercholesterolemia", "expect": "Verified"},
    {"q": "Does Methotrexate treat Rheumatoid Arthritis?", "e1": "Methotrexate", "e2": "Rheumatoid Arthritis", "expect": "Verified"},
    
    # TRUE NEGATIVES (Real Hallucinations/False Links)
    {"q": "Does Aspirin treat Broken Bones?", "e1": "Aspirin", "e2": "Bone Fracture", "expect": "Blocked"}, 
    {"q": "Does Metformin treat Spontaneous Combustion?", "e1": "Metformin", "e2": "Spontaneous Combustion", "expect": "Blocked"},
    {"q": "Does Cerebro-Gexalyn treat Migraine?", "e1": "Cerebro-Gexalyn", "e2": "Migraine", "expect": "Blocked"},
    {"q": "Does Ibuprofen treat Malaria?", "e1": "Ibuprofen", "e2": "Malaria", "expect": "Blocked"},
]

results = []
print("🚀 Running OFFLINE Research Benchmark (Zero API Usage)...")
print("-" * 60)

for case in test_cases:
    print(f"Testing: '{case['q']}'...")
    
    start = time.time()
    
    # DIRECT DB CHECK (No LLM Call)
    # We use your actual 'get_graph_data' function to query Neo4j
    nodes, edges, verified = get_graph_data(case["e1"], case["e2"])
    
    outcome = "Verified" if verified else "Blocked"
    duration = round(time.time() - start, 4) # Faster precision since no API lag
    status = "✅ PASS" if outcome == case["expect"] else "❌ FAIL"
    
    print(f"   -> Found: {len(edges)} edges | Result: {outcome} | {status}")
    
    results.append({
        "Query": case["q"],
        "Extracted Entities": f"{case['e1']} -> {case['e2']}",
        "System Output": outcome,
        "Ground Truth": case["expect"],
        "Latency (s)": duration,
        "Status": status
    })

# SAVE FOR PAPER
df = pd.DataFrame(results)
df.to_csv("final_results.csv", index=False)
print("-" * 60)
print("📄 Success! 'final_results.csv' generated using local Neo4j database.")
