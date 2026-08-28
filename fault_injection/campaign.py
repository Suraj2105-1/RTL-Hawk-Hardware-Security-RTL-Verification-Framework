"""
==============================================================================
Module: campaign.py
Description: Automated fault campaign executor. Runs parameter sweeps,
captures differential outputs, computes SDC (Silent Data Corruption) metrics,
and saves structured CSV reports.
==============================================================================
"""

import os
import csv
from typing import List
from injector import RTLSimulator, FaultExperiment, generate_campaign_grid

def run_fault_campaign(
    csv_out: str = "reports/fault_results.csv",
    mitigation_csv_out: str = "reports/mitigation_results.csv",
    key: int = 0x5C,
    plaintexts: List[int] = None
):
    if plaintexts is None:
        plaintexts = [0x3A, 0x01, 0x7F, 0xC4]

    os.makedirs(os.path.dirname(csv_out), exist_ok=True)
    sim = RTLSimulator(key=key)

    fault_records = []
    mitigation_records = []

    print(f"[*] Launching RTL-Hawk Fault Injection Campaign...")
    print(f"[*] Secret Key: 0x{key:02X} | Input vectors: {len(plaintexts)}")

    for pt in plaintexts:
        grid = generate_campaign_grid(plaintext=pt, key=key)
        for exp in grid:
            # Baseline (Unmitigated) simulation
            res = sim.simulate(pt, exp, mitigated=False)
            is_corrupted = (res.faulty_output != res.expected_output)
            # In unmitigated core, any corruption escapes as Silent Data Corruption (SDC)
            sdc = 1 if is_corrupted else 0

            fault_records.append({
                "plaintext": f"{exp.plaintext:02X}",
                "key": f"{exp.key:02X}",
                "fault_type": exp.fault_type,
                "bit": exp.bit,
                "cycle": exp.cycle,
                "expected": f"{res.expected_output:02X}",
                "faulty": f"{res.faulty_output:02X}",
                "difference": f"{(res.expected_output ^ res.faulty_output):02X}",
                "hamming_distance": res.hamming_distance,
                "corrupted": 1 if is_corrupted else 0,
                "sdc": sdc,
                "detected": 1 if is_corrupted else 0
            })

            # Hardened (Mitigated) simulation
            res_mit = sim.simulate(pt, exp, mitigated=True)
            alarm_raised = 1 if res_mit.detected else 0
            # If alarm raised, ciphertext was suppressed (0x00) -> SDC is 0
            mit_sdc = 1 if (is_corrupted and not alarm_raised) else 0

            mitigation_records.append({
                "plaintext": f"{exp.plaintext:02X}",
                "key": f"{exp.key:02X}",
                "fault_type": exp.fault_type,
                "bit": exp.bit,
                "cycle": exp.cycle,
                "expected": f"{res_mit.expected_output:02X}",
                "faulty": f"{res_mit.faulty_output:02X}",
                "alarm_raised": alarm_raised,
                "sdc": mit_sdc,
                "hamming_distance": res_mit.hamming_distance
            })

    # Save fault_results.csv
    with open(csv_out, mode="w", newline="", encoding="utf-8") as f:
        fieldnames = ["plaintext", "key", "fault_type", "bit", "cycle", "expected", "faulty", "difference", "hamming_distance", "corrupted", "sdc", "detected"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(fault_records)

    # Save mitigation_results.csv
    with open(mitigation_csv_out, mode="w", newline="", encoding="utf-8") as f:
        fieldnames = ["plaintext", "key", "fault_type", "bit", "cycle", "expected", "faulty", "alarm_raised", "sdc", "hamming_distance"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(mitigation_records)

    print(f"[+] Successfully exported {len(fault_records)} fault injection records to {csv_out}")
    print(f"[+] Successfully exported {len(mitigation_records)} mitigation records to {mitigation_csv_out}")

if __name__ == "__main__":
    run_fault_campaign()
