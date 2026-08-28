"""
==============================================================================
Script: run_all.py
Description: Master end-to-end execution runner for RTL-Hawk framework.
Executes functional simulation, fault injection campaigns, side-channel
correlation analysis, and plot rendering.
==============================================================================
"""

import os
import sys

# Add project subdirectories to sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "fault_injection"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "side_channel"))

from injector import RTLSimulator
from campaign import run_fault_campaign
from analyzer import analyze_fault_campaign
from trace_generator import generate_multi_trace_dataset, plot_simulated_trace
from correlation import execute_leakage_analysis

def main():
    print("================================================================================")
    print("  RTL-Hawk: Fault Injection & Simulated Side-Channel Vulnerability Analysis   ")
    print("================================================================================")
    print(f"[*] Workspace Root: {PROJECT_ROOT}\n")

    os.chdir(PROJECT_ROOT)

    # 1. Baseline Functional Verification
    print("[1/5] Running Baseline Functional Verification...")
    sim = RTLSimulator(key=0x5C)
    res1 = sim.simulate(plaintext=0x3A)
    print(f"      - Vector 1: Plaintext=0x3A, Key=0x5C -> Ciphertext=0x{res1.expected_output:02X}")
    res2 = sim.simulate(plaintext=0x01)
    print(f"      - Vector 2: Plaintext=0x01, Key=0x5C -> Ciphertext=0x{res2.expected_output:02X}")

    if "--simulation-only" in sys.argv:
        print("[+] Simulation check completed.")
        return

    # 2. Automated Fault Campaign
    print("\n[2/5] Running Systematic Fault Campaign (Bit-Flip, Stuck-at-0, Stuck-at-1)...")
    run_fault_campaign(
        csv_out="reports/fault_results.csv",
        mitigation_csv_out="reports/mitigation_results.csv",
        key=0x5C
    )

    # 3. Fault Campaign Analysis & Plots
    print("\n[3/5] Computing Fault Statistics & Plotting Sensitivity/Detection Rates...")
    analyze_fault_campaign(
        fault_csv="reports/fault_results.csv",
        mitigation_csv="reports/mitigation_results.csv",
        plot_dir="side_channel/plots"
    )

    # 4. Simulated Switching Trace Generation
    print("\n[4/5] Generating RTL Switching-Activity Trace Dataset...")
    _, clean_tr, _ = generate_multi_trace_dataset(num_traces=10, key=0x5C)
    plot_simulated_trace(clean_tr[0], plot_path="side_channel/plots/simulated_trace.png")

    # 5. Side-Channel Correlation Power Analysis (CPA)
    print("\n[5/5] Executing Correlation Power Analysis (CPA) & Noise Sensitivity...")
    execute_leakage_analysis(
        num_traces=1000,
        true_key=0x5C,
        noise_sigma=0.5,
        csv_out="reports/leakage_results.csv",
        plot_dir="side_channel/plots"
    )

    print("\n================================================================================")
    print("  [SUCCESS] All RTL-Hawk Campaigns, Simulations & Visualizations Generated!  ")
    print("  - Reports      : reports/fault_results.csv, leakage_results.csv, mitigation_results.csv")
    print("  - Visual Plots : side_channel/plots/")
    print("================================================================================")

if __name__ == "__main__":
    main()
