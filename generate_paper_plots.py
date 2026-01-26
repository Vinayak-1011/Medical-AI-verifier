import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import pandas as pd

# SET STYLE FOR SCIENTIFIC PAPERS
sns.set_style("whitegrid")
plt.rcParams.update({'font.size': 12, 'font.family': 'sans-serif'})

# -------------------------------------------------------
# FIGURE 1: CONFUSION MATRIX (The Safety Proof)
# Data from your "Strict Mode" Benchmark
# TN=100 (Correctly Blocked), FP=0 (No Hallucinations)
# FN=1 (Missed), TP=99 (Verified)
# -------------------------------------------------------
def plot_confusion_matrix():
    # Matrix format: [[TN, FP], [FN, TP]]
    cm_data = np.array([[100, 0], [1, 99]])
    
    # Labels for the plot
    labels = ["Blocked", "Verified"]
    
    plt.figure(figsize=(6, 5))
    
    # Create Heatmap
    sns.heatmap(cm_data, annot=True, fmt='d', cmap='Blues', 
                xticklabels=labels, yticklabels=labels, 
                linewidths=1, linecolor='black', cbar=False,
                annot_kws={"size": 16, "weight": "bold"})
    
    plt.xlabel("System Output (Predicted)", fontweight='bold')
    plt.ylabel("Ground Truth (Actual)", fontweight='bold')
    plt.title("Confusion Matrix: Strict Verification Mode", pad=20)
    
    plt.tight_layout()
    plt.savefig("Fig_Confusion_Matrix.png", dpi=300)
    print("✅ Generated 'Fig_Confusion_Matrix.png'")

# -------------------------------------------------------
# FIGURE 2: STRICT VS PRODUCTION MODE (The Trade-off)
# Comparison of Precision (Safety) vs Recall (Coverage)
# -------------------------------------------------------
def plot_benchmark_comparison():
    # Data points
    modes = ['Strict Mode\n(Treatments Only)', 'Production Mode\n(Symptoms Enabled)']
    precision = [100.0, 73.8]  # Strict is safer
    recall =    [99.0, 99.0]   # Both found the valid treatments
    
    x = np.arange(len(modes))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    rects1 = ax.bar(x - width/2, precision, width, label='Precision (Safety)', color='#2ca02c') # Green
    rects2 = ax.bar(x + width/2, recall, width, label='Recall (Coverage)', color='#1f77b4')    # Blue

    ax.set_ylabel('Percentage (%)')
    ax.set_title('Impact of Verification Mode on Safety Metrics')
    ax.set_xticks(x)
    ax.set_xticklabels(modes)
    ax.legend(loc='lower center')
    ax.set_ylim(0, 115) # Room for labels

    # Helper to add text labels on bars
    def autolabel(rects):
        for rect in rects:
            height = rect.get_height()
            ax.annotate(f'{height}%',
                        xy=(rect.get_x() + rect.width / 2, height),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha='center', va='bottom', fontweight='bold')

    autolabel(rects1)
    autolabel(rects2)

    plt.tight_layout()
    plt.savefig("Fig_Benchmark_Comparison.png", dpi=300)
    print("✅ Generated 'Fig_Benchmark_Comparison.png'")

if __name__ == "__main__":
    plot_confusion_matrix()
    plot_benchmark_comparison()
