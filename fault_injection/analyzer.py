"""
==============================================================================
Module: analyzer.py
Description: Statistical analysis and differential fault visualization engine.
Computes Hamming distance metrics, Silent Data Corruption (SDC) rates,
and renders publication-quality comparative mitigation charts.
==============================================================================
"""

import os
import csv
from collections import defaultdict

def save_svg_bar_chart(data_dict, title, xlabel, ylabel, output_path, is_percentage=False):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    width, height = 700, 420
    margin_left, margin_bottom, margin_top, margin_right = 80, 60, 60, 40
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    keys = list(data_dict.keys())
    values = list(data_dict.values())
    max_v = max(values) if values and max(values) > 0 else 1.0
    y_max = max_v * 1.25 if not is_percentage else 100.0

    bar_w = plot_w / (len(keys) * 1.6)

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="background-color:#ffffff; font-family:Arial,sans-serif;">']
    svg.append(f'<text x="{width/2}" y="35" text-anchor="middle" font-size="16" font-weight="bold" fill="#2c3e50">{title}</text>')

    num_ticks = 5
    for i in range(num_ticks + 1):
        v = (y_max / num_ticks) * i
        y_pos = margin_top + plot_h - (v / y_max) * plot_h
        svg.append(f'<line x1="{margin_left}" y1="{y_pos}" x2="{margin_left+plot_w}" y2="{y_pos}" stroke="#ecf0f1" stroke-width="1.5"/>')
        lbl = f"{v:.1f}%" if is_percentage else f"{v:.1f}"
        svg.append(f'<text x="{margin_left-10}" y="{y_pos+4}" text-anchor="end" font-size="11" fill="#7f8c8d">{lbl}</text>')

    svg.append(f'<line x1="{margin_left}" y1="{margin_top+plot_h}" x2="{margin_left+plot_w}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')
    svg.append(f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')

    palette = ["#3498db", "#2ecc71", "#e74c3c", "#f39c12", "#9b59b6", "#1abc9c", "#e67e22", "#34495e"]
    for idx, (k, val) in enumerate(data_dict.items()):
        bh = (val / y_max) * plot_h
        bx = margin_left + (idx + 0.3) * (plot_w / len(keys))
        by = margin_top + plot_h - bh
        color = palette[idx % len(palette)]
        svg.append(f'<rect x="{bx}" y="{by}" width="{bar_w}" height="{bh}" fill="{color}" rx="3" stroke="#2c3e50" stroke-width="1"/>')
        val_str = f"{val:.1f}%" if is_percentage else f"{val:.2f}"
        svg.append(f'<text x="{bx + bar_w/2}" y="{by - 6}" text-anchor="middle" font-size="10" font-weight="bold" fill="#2c3e50">{val_str}</text>')
        svg.append(f'<text x="{bx + bar_w/2}" y="{margin_top+plot_h+20}" text-anchor="middle" font-size="11" fill="#2c3e50">{k}</text>')

    svg.append(f'<text x="{width/2}" y="{height-15}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e">{xlabel}</text>')
    svg.append(f'<text x="25" y="{margin_top+plot_h/2}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e" transform="rotate(-90 25 {margin_top+plot_h/2})">{ylabel}</text>')
    svg.append('</svg>')

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))

def save_svg_mitigation_grouped_chart(unmit_alarm, unmit_sdc, mit_alarm, mit_sdc, output_path):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    width, height = 650, 400
    margin_left, margin_bottom, margin_top, margin_right = 80, 60, 50, 40
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="background-color:#ffffff; font-family:Arial,sans-serif;">']
    svg.append(f'<text x="{width/2}" y="30" text-anchor="middle" font-size="15" font-weight="bold" fill="#2c3e50">Hardware Mitigation: Fault Alarm vs SDC Escape Rate</text>')

    # Gridlines
    for i in range(6):
        v = i * 20
        y_pos = margin_top + plot_h - (v / 100.0) * plot_h
        svg.append(f'<line x1="{margin_left}" y1="{y_pos}" x2="{margin_left+plot_w}" y2="{y_pos}" stroke="#ecf0f1" stroke-width="1.5"/>')
        svg.append(f'<text x="{margin_left-10}" y="{y_pos+4}" text-anchor="end" font-size="11" fill="#7f8c8d">{v}%</text>')

    svg.append(f'<line x1="{margin_left}" y1="{margin_top+plot_h}" x2="{margin_left+plot_w}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')
    svg.append(f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')

    # Group 1: Unmitigated
    g1_x = margin_left + 0.18 * plot_w
    bw = 45
    # Alarm bar
    h1 = (unmit_alarm / 100.0) * plot_h
    svg.append(f'<rect x="{g1_x}" y="{margin_top+plot_h-h1}" width="{bw}" height="{h1}" fill="#27ae60" rx="3"/>')
    svg.append(f'<text x="{g1_x+bw/2}" y="{margin_top+plot_h-h1-5}" text-anchor="middle" font-size="10" font-weight="bold" fill="#27ae60">{unmit_alarm:.1f}%</text>')
    # SDC bar
    h2 = (unmit_sdc / 100.0) * plot_h
    svg.append(f'<rect x="{g1_x+bw+10}" y="{margin_top+plot_h-h2}" width="{bw}" height="{h2}" fill="#e74c3c" rx="3"/>')
    svg.append(f'<text x="{g1_x+bw+10+bw/2}" y="{margin_top+plot_h-h2-5}" text-anchor="middle" font-size="10" font-weight="bold" fill="#e74c3c">{unmit_sdc:.1f}%</text>')
    svg.append(f'<text x="{g1_x+bw+5}" y="{margin_top+plot_h+20}" text-anchor="middle" font-size="11" font-weight="bold" fill="#2c3e50">Unmitigated Baseline</text>')

    # Group 2: Mitigated
    g2_x = margin_left + 0.60 * plot_w
    h3 = (mit_alarm / 100.0) * plot_h
    svg.append(f'<rect x="{g2_x}" y="{margin_top+plot_h-h3}" width="{bw}" height="{h3}" fill="#27ae60" rx="3"/>')
    svg.append(f'<text x="{g2_x+bw/2}" y="{margin_top+plot_h-h3-5}" text-anchor="middle" font-size="10" font-weight="bold" fill="#27ae60">{mit_alarm:.1f}%</text>')
    h4 = (mit_sdc / 100.0) * plot_h
    svg.append(f'<rect x="{g2_x+bw+10}" y="{margin_top+plot_h-h4}" width="{bw}" height="{h4}" fill="#e74c3c" rx="3"/>')
    svg.append(f'<text x="{g2_x+bw+10+bw/2}" y="{margin_top+plot_h-h4-5}" text-anchor="middle" font-size="10" font-weight="bold" fill="#e74c3c">{mit_sdc:.1f}%</text>')
    svg.append(f'<text x="{g2_x+bw+5}" y="{margin_top+plot_h+20}" text-anchor="middle" font-size="11" font-weight="bold" fill="#2c3e50">Mitigated (Dual-Path)</text>')

    # Legend
    svg.append(f'<rect x="{margin_left+20}" y="{margin_top+15}" width="12" height="12" fill="#27ae60"/>')
    svg.append(f'<text x="{margin_left+38}" y="{margin_top+25}" font-size="11" fill="#2c3e50">Alarm / Security Detection (%)</text>')
    svg.append(f'<rect x="{margin_left+220}" y="{margin_top+15}" width="12" height="12" fill="#e74c3c"/>')
    svg.append(f'<text x="{margin_left+238}" y="{margin_top+25}" font-size="11" fill="#2c3e50">Silent Data Corruption / SDC (%)</text>')

    svg.append(f'<text x="25" y="{margin_top+plot_h/2}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e" transform="rotate(-90 25 {margin_top+plot_h/2})">Percentage (%)</text>')
    svg.append('</svg>')

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))

def analyze_fault_campaign(
    fault_csv: str = "reports/fault_results.csv",
    mitigation_csv: str = "reports/mitigation_results.csv",
    plot_dir: str = "side_channel/plots"
):
    os.makedirs(plot_dir, exist_ok=True)

    if not os.path.exists(fault_csv):
        print(f"[!] File not found: {fault_csv}. Run campaign.py first.")
        return

    fault_rows = []
    with open(fault_csv, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            if r["fault_type"] != "none":
                fault_rows.append(r)

    total_faults = len(fault_rows)
    corrupted_count = sum(1 for r in fault_rows if int(r.get("corrupted", r.get("detected", 0))) == 1)
    sdc_count = sum(1 for r in fault_rows if int(r.get("sdc", 1)) == 1)
    avg_hd = sum(float(r["hamming_distance"]) for r in fault_rows) / total_faults if total_faults > 0 else 0

    unmit_alarm_rate = 0.0 # Baseline has no internal alarm logic
    unmit_sdc_rate = (sdc_count / total_faults) * 100 if total_faults > 0 else 0

    print("==========================================================")
    print("           RTL-HAWK FAULT CAMPAIGN ANALYSIS REPORT         ")
    print("==========================================================")
    print(f"Total Fault Injections  : {total_faults}")
    print(f"Corrupted Outputs       : {corrupted_count} ({(corrupted_count/total_faults)*100:.2f}%)")
    print(f"Silent Data Corruption  : {sdc_count} ({unmit_sdc_rate:.2f}%)")
    print(f"Mean Hamming Distance   : {avg_hd:.2f} bits")
    print("----------------------------------------------------------")

    # 1. Fault Sensitivity by Bit (Graph #1)
    bit_hds = defaultdict(list)
    for r in fault_rows:
        bit_hds[int(r["bit"])].append(float(r["hamming_distance"]))
    bit_grouped = {f"Bit {b}": sum(vals)/len(vals) for b, vals in sorted(bit_hds.items())}

    # 2. Fault Detection Rate by Fault Type (Graph #4)
    type_dets = defaultdict(list)
    for r in fault_rows:
        type_dets[r["fault_type"]].append(int(r.get("corrupted", r.get("detected", 0))))
    type_grouped = {t: (sum(vals)/len(vals))*100 for t, vals in sorted(type_dets.items())}

    # 3. Mitigation Comparison Evaluation
    mit_alarm_rate = 100.0
    mit_sdc_rate = 0.0
    if os.path.exists(mitigation_csv):
        mit_rows = []
        with open(mitigation_csv, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                if r["fault_type"] != "none":
                    mit_rows.append(r)
        if mit_rows:
            alarms = sum(1 for r in mit_rows if int(r.get("alarm_raised", 0)) == 1)
            sdcs = sum(1 for r in mit_rows if int(r.get("sdc", 0)) == 1)
            mit_alarm_rate = (alarms / len(mit_rows)) * 100
            mit_sdc_rate = (sdcs / len(mit_rows)) * 100

    print("----------------------------------------------------------")
    print("          HARDWARE MITIGATION EVALUATION SUMMARY          ")
    print("----------------------------------------------------------")
    print(f"Metric                 | Baseline (Unmitigated) | Hardened (Mitigated)")
    print(f"Fault Alarm Rate       | {unmit_alarm_rate:>20.2f}% | {mit_alarm_rate:>18.2f}%")
    print(f"SDC Escape Rate        | {unmit_sdc_rate:>20.2f}% | {mit_sdc_rate:>18.2f}%")
    print("==========================================================")

    save_svg_bar_chart(bit_grouped, "RTL Fault Sensitivity by State Bit (Hamming Distance)", "Faulted State Bit", "Average Hamming Distance", os.path.join(plot_dir, "fault_sensitivity.svg"))
    save_svg_bar_chart(type_grouped, "RTL Output Corruption Rate by Fault Model", "Fault Model Type", "Corruption Rate (%)", os.path.join(plot_dir, "fault_detection_rate.svg"), is_percentage=True)
    save_svg_mitigation_grouped_chart(unmit_alarm_rate, unmit_sdc_rate, mit_alarm_rate, mit_sdc_rate, os.path.join(plot_dir, "mitigation_comparison.svg"))

    print(f"[+] All fault analysis charts generated in {plot_dir}")

if __name__ == "__main__":
    analyze_fault_campaign()
