"""
==============================================================================
Script: execute_all.py
Description: Master direct execution runner for upgraded RTL-Hawk framework.
Executes:
  1. Baseline RTL Functional Verification
  2. Automated Parameterized Fault Campaign (384 runs with SDC categorization)
  3. Statistical Differential Analysis & Hardware Mitigation Evaluation
  4. True Signal-Level VCD / Register Switching Activity Power Proxy Modeling
  5. Pearson CPA Attack, Measurements to Disclose (MTD) Sweep & Noise Robustness
==============================================================================
"""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "fault_injection"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "side_channel"))

from injector import RTLSimulator
from campaign import run_fault_campaign
from analyzer import analyze_fault_campaign
from trace_generator import generate_multi_trace_dataset, plot_simulated_trace
from correlation import execute_leakage_analysis

def run():
    print("================================================================================")
    print("  RTL-Hawk: Fault Injection & Simulated Side-Channel Vulnerability Analysis   ")
    print("================================================================================")
    print(f"[*] Workspace Root: {PROJECT_ROOT}\n")

    os.chdir(PROJECT_ROOT)

    # 1. Baseline RTL Functional Verification
    print("[Phase 1/5] Baseline RTL Functional Simulation:")
    sim = RTLSimulator(key=0x5C)
    res1 = sim.simulate(plaintext=0x3A)
    print(f"   -> Vector 1 (Plaintext=0x3A, Key=0x5C): Expected Ciphertext=0x{res1.expected_output:02X}, Evaluated=0x{res1.faulty_output:02X}")
    res2 = sim.simulate(plaintext=0x01)
    print(f"   -> Vector 2 (Plaintext=0x01, Key=0x5C): Expected Ciphertext=0x{res2.expected_output:02X}, Evaluated=0x{res2.faulty_output:02X}")

    # 2. Automated Fault Campaign
    print("\n[Phase 2/5] Running Automated Fault Injection Campaign (384 injections across 4 plaintexts)...")
    run_fault_campaign(
        csv_out="reports/fault_results.csv",
        mitigation_csv_out="reports/mitigation_results.csv",
        key=0x5C,
        plaintexts=[0x3A, 0x01, 0x7F, 0xC4]
    )

    # 3. Fault Campaign Statistics & Mitigation Evaluation
    print("\n[Phase 3/5] Computing Fault Sensitivity, SDC Rates & Mitigation Comparison...")
    analyze_fault_campaign(
        fault_csv="reports/fault_results.csv",
        mitigation_csv="reports/mitigation_results.csv",
        plot_dir="side_channel/plots"
    )

    # 4. Simulated Side-Channel Switching Activity
    print("\n[Phase 4/5] Extracting RTL Signal-Transition (Multi-Register Toggle) Traces...")
    _, clean_tr, _ = generate_multi_trace_dataset(num_traces=10, key=0x5C)
    plot_simulated_trace(clean_tr[0], plot_path="side_channel/plots/simulated_trace.svg")

    # 5. Statistical Pearson Correlation Power Analysis (CPA) & MTD Sweep
    print("\n[Phase 5/5] Executing Pearson CPA Attack, MTD Scaling Sweep & Noise Analysis...")
    execute_leakage_analysis(
        num_traces=1000,
        true_key=0x5C,
        noise_sigma=0.5,
        csv_out="reports/leakage_results.csv",
        plot_dir="side_channel/plots"
    )

    print("\n================================================================================")
    print("  [SUCCESS] All Upgraded RTL-Hawk Verification Suites & Charts Generated!      ")
    print("  - Reports: reports/fault_results.csv, leakage_results.csv, mitigation_results.csv")
    print("  - Plots  : side_channel/plots/ (correlation_vs_key, mtd_curve, noise_sensitivity,")
    print("             fault_sensitivity, fault_detection_rate, mitigation_comparison, simulated_trace)")
    print("================================================================================")

if __name__ == "__main__":
    run()
