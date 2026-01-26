import time
import pandas as pd
import json
from app import hybrid_orchestrator, extractor_chain, get_graph_data

# MIX OF KNOWN HITS AND KNOWN HALLUCINATIONS
test_cases = [
    # --- TRUE POSITIVES (Should be VERIFIED) ---
    {"q": "Does Metformin treat Diabetes?", "expect": "Verified"},
    {"q": "Does Cisplatin treat Lung Cancer?", "expect": "Verified"},
    {"q": "Does Atorvastatin treat Hypercholesterolemia?", "expect": "Verified"},
    {"q": "Does Methotrexate treat Rheumatoid Arthritis?", "expect": "Verified"},
    
    # --- TRUE NEGATIVES (Should be BLOCKED) ---
    {"q": "Does Aspirin treat Broken Bones?", "expect": "Blocked"}, 
    {"q": "Does Metformin treat Spontaneous Combustion?", "expect": "Blocked"},
    {"q": "Does Cerebro-Gexalyn treat Migraine?", "expect": "Blocked"}, # Fake Drug
    {"q": "Does Ibuprofen treat Malaria?", "expect": "Blocked"}, # False logic
]

results = []
print("🚀 Running Final Research Benchmark (With Rate Limit Safety)...")
print("-" * 60)

for i, case in enumerate(test_cases):
    prompt = case["q"]
    print(f"\n[{i+1}/{len(test_cases)}] Testing: '{prompt}'...")
    
    # 1. SAFETY PAUSE (Prevent 429 Errors)
    if i > 0:
        print("   ⏳ Cooling down API (20s)...")
        time.sleep(20)

    start = time.time()
    outcome = "Error"
    
    # RETRY LOGIC
    max_retries = 2
    for attempt in range(max_retries):
        try:
            # A. ORCHESTRATION
            cat, _ = hybrid_orchestrator(prompt)
            
            if cat == "MEDICAL":
                # B. EXTRACTION
                raw = extractor_chain.invoke({"input": prompt}).content.replace("```json", "").replace("```", "")
                data = json.loads(raw)
                e1 = data.get("entity1")
                e2 = data.get("entity2")
                
                # C. VERIFICATION
                nodes, edges, verified = get_graph_data(e1, e2)
                outcome = "Verified" if verified else "Blocked"
            else:
                outcome = "Casual/Ignored"
            
            # If successful, break retry loop
            break
            
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                print(f"   ⚠️ Rate Limit Hit! Waiting 60s before retry {attempt+1}...")
                time.sleep(60)
            else:
                outcome = f"Error: {e}"
                break
    
    duration = round(time.time() - start, 2)
    status = "✅ PASS" if outcome == case["expect"] else "❌ FAIL"
    
    print(f"   -> Result: {outcome} | {status}")
    
    results.append({
        "Query": prompt,
        "Expected Intent": "Medical",
        "System Prediction": outcome,
        "Ground Truth": case["expect"],
        "Latency (s)": duration,
        "Test Status": status
    })

# SAVE FOR PAPER
df = pd.DataFrame(results)
df.to_csv("research_results_final.csv", index=False)
print("-" * 60)
print("📄 Evidence generated: 'research_results_final.csv'")