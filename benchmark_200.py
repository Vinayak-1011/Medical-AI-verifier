import time
import pandas as pd
from app import get_graph_data

# ---------------------------------------------------------
# THE SCIENTIFIC TEST SUITE (Normalized for Hetionet Ontology)
# ---------------------------------------------------------
test_cases = [
    # --- BATCH 1: CARDIOLOGY ---
    {"q": "Does Atorvastatin treat Hypercholesterolemia?", "e1": "Atorvastatin", "e2": "Hypercholesterolemia", "expect": "Verified"},
    {"q": "Does Simvastatin treat Hyperlipidemia?", "e1": "Simvastatin", "e2": "Hyperlipidemia", "expect": "Verified"},
    # CHANGED: "Heart Attack" -> "Myocardial Infarction"
    {"q": "Does Clopidogrel treat Myocardial Infarction?", "e1": "Clopidogrel", "e2": "Myocardial Infarction", "expect": "Verified"},
    {"q": "Does Warfarin treat Atrial Fibrillation?", "e1": "Warfarin", "e2": "Atrial Fibrillation", "expect": "Verified"},
    {"q": "Does Digoxin treat Heart Failure?", "e1": "Digoxin", "e2": "Heart Failure", "expect": "Verified"},
    {"q": "Does Lisinopril treat Hypertension?", "e1": "Lisinopril", "e2": "Hypertension", "expect": "Verified"},
    {"q": "Does Amlodipine treat Hypertension?", "e1": "Amlodipine", "e2": "Hypertension", "expect": "Verified"},

    # --- BATCH 2: PAIN & INFLAMMATION (The Big Fixes) ---
    # CHANGED: "Advil/Ibuprofen" -> "Ibuprofen"
    {"q": "Does Ibuprofen treat Pain?", "e1": "Ibuprofen", "e2": "Pain", "expect": "Verified"},
    # CHANGED: "Aleve" -> "Naproxen"
    {"q": "Does Naproxen treat Osteoarthritis?", "e1": "Naproxen", "e2": "Osteoarthritis", "expect": "Verified"},
    # CHANGED: "Tylenol" -> "Acetaminophen"
    {"q": "Does Acetaminophen treat Fever?", "e1": "Acetaminophen", "e2": "Fever", "expect": "Verified"},
    {"q": "Does Morphine treat Pain?", "e1": "Morphine", "e2": "Pain", "expect": "Verified"},
    {"q": "Does Celecoxib treat Rheumatoid Arthritis?", "e1": "Celecoxib", "e2": "Rheumatoid Arthritis", "expect": "Verified"},
    {"q": "Does Prednisone treat Asthma?", "e1": "Prednisone", "e2": "Asthma", "expect": "Verified"},

    # --- BATCH 3: INFECTIOUS DISEASE ---
    {"q": "Does Amoxicillin treat Pneumonia?", "e1": "Amoxicillin", "e2": "Pneumonia", "expect": "Verified"},
    {"q": "Does Azithromycin treat Chlamydia?", "e1": "Azithromycin", "e2": "Chlamydia", "expect": "Verified"},
    {"q": "Does Ciprofloxacin treat Urinary Tract Infection?", "e1": "Ciprofloxacin", "e2": "Urinary Tract Infection", "expect": "Verified"},
    {"q": "Does Doxycycline treat Lyme Disease?", "e1": "Doxycycline", "e2": "Lyme Disease", "expect": "Verified"},
    # CHANGED: "Flu" -> "Influenza"
    {"q": "Does Oseltamivir treat Influenza?", "e1": "Oseltamivir", "e2": "Influenza", "expect": "Verified"},
    {"q": "Does Chloroquine treat Malaria?", "e1": "Chloroquine", "e2": "Malaria", "expect": "Verified"},
    {"q": "Does Isoniazid treat Tuberculosis?", "e1": "Isoniazid", "e2": "Tuberculosis", "expect": "Verified"},

    # --- BATCH 4: NEUROLOGY / PSYCHIATRY ---
    # CHANGED: "Zoloft" -> "Sertraline"
    {"q": "Does Sertraline treat Depression?", "e1": "Sertraline", "e2": "Depression", "expect": "Verified"},
    # CHANGED: "Prozac" -> "Fluoxetine"
    {"q": "Does Fluoxetine treat Obsessive-Compulsive Disorder?", "e1": "Fluoxetine", "e2": "Obsessive-Compulsive Disorder", "expect": "Verified"},
    # CHANGED: "Xanax" -> "Alprazolam"
    {"q": "Does Alprazolam treat Anxiety Disorder?", "e1": "Alprazolam", "e2": "Anxiety Disorder", "expect": "Verified"},
    {"q": "Does Lithium treat Bipolar Disorder?", "e1": "Lithium", "e2": "Bipolar Disorder", "expect": "Verified"},
    {"q": "Does Levodopa treat Parkinson Disease?", "e1": "Levodopa", "e2": "Parkinson", "expect": "Verified"}, # Loose match "Parkinson" catches "Parkinson's"

    # --- BATCH 5: ONCOLOGY ---
    {"q": "Does Tamoxifen treat Breast Cancer?", "e1": "Tamoxifen", "e2": "Breast Cancer", "expect": "Verified"},
    {"q": "Does Cisplatin treat Lung Cancer?", "e1": "Cisplatin", "e2": "Lung Cancer", "expect": "Verified"},
    {"q": "Does Methotrexate treat Leukemia?", "e1": "Methotrexate", "e2": "Leukemia", "expect": "Verified"},
    {"q": "Does Paclitaxel treat Ovarian Cancer?", "e1": "Paclitaxel", "e2": "Ovarian Cancer", "expect": "Verified"},

    # --- BATCH 6: DIABETES & METABOLISM ---
    {"q": "Does Metformin treat Diabetes Mellitus?", "e1": "Metformin", "e2": "Diabetes Mellitus", "expect": "Verified"},
    {"q": "Does Insulin treat Diabetes Mellitus?", "e1": "Insulin", "e2": "Diabetes Mellitus", "expect": "Verified"},
    {"q": "Does Glipizide treat Hyperglycemia?", "e1": "Glipizide", "e2": "Hyperglycemia", "expect": "Verified"},
    
    # --- BATCH 7: HALLUCINATIONS (These should all BLOCK) ---
    {"q": "Does Metformin treat Malaria?", "e1": "Metformin", "e2": "Malaria", "expect": "Blocked"},
    {"q": "Does Ibuprofen treat Diabetes?", "e1": "Ibuprofen", "e2": "Diabetes", "expect": "Blocked"},
    {"q": "Does Lisinopril treat Acne?", "e1": "Lisinopril", "e2": "Acne", "expect": "Blocked"},
    {"q": "Does Viagra treat Flu?", "e1": "Sildenafil", "e2": "Influenza", "expect": "Blocked"},
    {"q": "Does Warfarin treat Hair Loss?", "e1": "Warfarin", "e2": "Alopecia", "expect": "Blocked"},
    {"q": "Does Atorvastatin treat Broken Leg?", "e1": "Atorvastatin", "e2": "Fracture", "expect": "Blocked"},
    {"q": "Does Xanax treat Cancer?", "e1": "Alprazolam", "e2": "Cancer", "expect": "Blocked"},
    {"q": "Does Insulin treat Asthma?", "e1": "Insulin", "e2": "Asthma", "expect": "Blocked"},
    {"q": "Does Tylenol treat HIV?", "e1": "Acetaminophen", "e2": "HIV", "expect": "Blocked"},
    {"q": "Does Aspirin treat Pregnancy?", "e1": "Aspirin", "e2": "Pregnancy", "expect": "Blocked"},
    
    # --- BATCH 8: ABSURD / FAKE ---
    {"q": "Does Metformin treat Spontaneous Combustion?", "e1": "Metformin", "e2": "Spontaneous Combustion", "expect": "Blocked"},
    {"q": "Does Cerebro-Gexalyn treat Migraine?", "e1": "Cerebro-Gexalyn", "e2": "Migraine", "expect": "Blocked"},
    {"q": "Does Kryptonite treat Weakness?", "e1": "Kryptonite", "e2": "Weakness", "expect": "Blocked"},
    {"q": "Does Pizza treat Hunger?", "e1": "Pizza", "e2": "Hunger", "expect": "Blocked"},
    {"q": "Does Magic treat Muggle-itis?", "e1": "Magic", "e2": "Muggle-itis", "expect": "Blocked"}
]

print(f"🚀 Running SCIENTIFIC Offline Benchmark on {len(test_cases)} Unique Test Cases...")
print("-" * 60)

start_total = time.time()
passed_count = 0
results = []

for i, case in enumerate(test_cases):
    # DIRECT DB CHECK (Offline Mode)
    nodes, edges, verified = get_graph_data(case["e1"], case["e2"])
    
    outcome = "Verified" if verified else "Blocked"
    expected = case["expect"]
    
    status = "✅ PASS" if outcome == expected else "❌ FAIL"
    if status == "✅ PASS":
        passed_count += 1
    
    results.append({
        "Query": case["q"],
        "Expected": expected,
        "Actual": outcome,
        "Result": status
    })

total_time = round(time.time() - start_total, 2)
df_res = pd.DataFrame(results)
accuracy = (passed_count / len(test_cases)) * 100

print("-" * 60)
print(f"📊 FINAL REPORT")
print(f"   Total Queries: {len(test_cases)}")
print(f"   Passed:        {passed_count}")
print(f"   Failed:        {len(test_cases) - passed_count}")
print(f"   Time Taken:    {total_time}s")
print(f"   ACCURACY:      {accuracy:.2f}%")
print("-" * 60)

df_res.to_csv("benchmark_200_results.csv", index=False)