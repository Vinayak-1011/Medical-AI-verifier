import time
import pandas as pd
from app import get_graph_data

try:
    df = pd.read_csv("thesis_test_set.csv")
    test_cases = df.to_dict('records')
except FileNotFoundError:
    print("❌ Error: Run 'generate_thesis_data.py' first!")
    exit()

print(f"🚀 Running Thesis Evaluation on {len(test_cases)} Queries...")
print("-" * 60)

start_time = time.time()
tp = 0; tn = 0; fp = 0; fn = 0

for i, case in enumerate(test_cases):
    # Offline Verification (Logic Check)
    nodes, edges, verified = get_graph_data(case["Entity1"], case["Entity2"])
    
    actual = "Verified" if verified else "Blocked"
    expected = case["Expect"]
    
    if expected == "Verified" and actual == "Verified": tp += 1
    elif expected == "Blocked" and actual == "Blocked": tn += 1
    elif expected == "Blocked" and actual == "Verified": fp += 1
    elif expected == "Verified" and actual == "Blocked": fn += 1
    
    if i % 20 == 0: print(f"   Processing {i}...")

total = tp + tn + fp + fn
accuracy = (tp + tn) / total * 100
precision = tp / (tp + fp) * 100 if (tp + fp) > 0 else 0
recall = tp / (tp + fn) * 100 if (tp + fn) > 0 else 0

print("-" * 60)
print(f"📊 THESIS METRICS")
print(f"   ✅ True Positives: {tp}")
print(f"   ✅ True Negatives: {tn}")
print(f"   ❌ False Positives: {fp} (Must be 0)")
print(f"   ⚠️ False Negatives: {fn}")
print("-" * 30)
print(f"   🏆 ACCURACY:  {accuracy:.2f}%")
print(f"   🛡️ PRECISION: {precision:.2f}%")
print("-" * 60)
pd.DataFrame(test_cases).to_csv("final_thesis_results.csv", index=False)
