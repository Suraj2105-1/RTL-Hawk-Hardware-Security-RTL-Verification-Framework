"""
==============================================================================
Module: correlation.py
Description: Advanced Statistical Correlation Power Analysis (CPA) Engine.
Includes:
  1. Full 256-Key Candidate Hypothesis Evaluation
  2. Measurements to Disclose (MTD) Trace Scaling Sweep (50 to 5,000 traces)
  3. Multi-level Measurement Noise Robustness Sweep (sigma = 0.0 to 3.0)
==============================================================================
"""

import os
import csv
import math
from typing import List, Tuple, Dict
from trace_generator import generate_multi_trace_dataset, sbox_lookup, count_bit_transitions

def pearson_correlation(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n == 0:
        return 0.0

    mean_x = sum(x) / n
    mean_y = sum(y) / n

    num = 0.0
    den_x = 0.0
    den_y = 0.0

    for xi, yi in zip(x, y):
        dx = xi - mean_x
        dy = yi - mean_y
        num += dx * dy
        den_x += dx * dx
        den_y += dy * dy

    den = math.sqrt(den_x * den_y)
    if den == 0:
        return 0.0
    return num / den

def run_correlation_attack(
    plaintexts: List[int],
    traces: List[List[float]],
    target_cycle_index: int = 0
) -> List[float]:
    """
    Evaluates Pearson correlation against intermediate physical switching model
    at target clock cycle (Cycle 1: Key Mixing & S-Box evaluation).
    Hypothetical model: bit transitions on S-box net = HW(sbox(0x00) ^ sbox(P ^ K_guess)).
    """
    num_traces = len(plaintexts)
    measured_column = [traces[i][target_cycle_index] for i in range(num_traces)]
    correlations = []
    sbox_rst = sbox_lookup(0x00)

    for k_guess in range(256):
        hypothetical = []
        for p in plaintexts:
            st = p ^ k_guess
            sub = sbox_lookup(st)
            # Physical switching proxy: state_reg toggles (0 ^ st) + sbox toggles (sbox(0) ^ sub)
            hypo_toggles = count_bit_transitions(0x00, st) + count_bit_transitions(sbox_rst, sub)
            hypothetical.append(float(hypo_toggles))

        r = pearson_correlation(hypothetical, measured_column)
        correlations.append(r)

    return correlations

def run_mtd_scaling_sweep(
    true_key: int = 0x5C,
    trace_counts: List[int] = None,
    noise_sigma: float = 0.5
) -> Dict[int, Dict[str, float]]:
    """
    Evaluates attack performance across increasing trace counts (MTD curve).
    Returns dictionary mapping trace_count -> {true_corr, max_ghost_corr, separation, success}.
    """
    if trace_counts is None:
        trace_counts = [50, 100, 250, 500, 1000, 2000, 5000]

    max_traces = max(trace_counts)
    all_p, _, all_noisy = generate_multi_trace_dataset(num_traces=max_traces, key=true_key, noise_sigma=noise_sigma, seed=42)

    results = {}
    for n in trace_counts:
        sub_p = all_p[:n]
        sub_t = all_noisy[:n]
        corrs = run_correlation_attack(sub_p, sub_t, target_cycle_index=0)
        abs_corrs = [abs(c) for c in corrs]

        true_val = abs_corrs[true_key]
        ghost_vals = [abs_corrs[k] for k in range(256) if k != true_key]
        max_ghost = max(ghost_vals) if ghost_vals else 0.0
        separation = true_val - max_ghost
        success = (separation > 0)

        results[n] = {
            "true_corr": true_val,
            "max_ghost": max_ghost,
            "separation": separation,
            "success": success
        }

    return results

def save_svg_mtd_curve(mtd_results: Dict[int, Dict[str, float]], output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    width, height = 750, 420
    margin_left, margin_bottom, margin_top, margin_right = 80, 60, 50, 40
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    trace_counts = list(mtd_results.keys())
    true_vals = [mtd_results[n]["true_corr"] for n in trace_counts]
    ghost_vals = [mtd_results[n]["max_ghost"] for n in trace_counts]

    y_max = 1.0
    num_pts = len(trace_counts)

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="background-color:#ffffff; font-family:Arial,sans-serif;">']
    svg.append(f'<text x="{width/2}" y="30" text-anchor="middle" font-size="16" font-weight="bold" fill="#2c3e50">Measurements to Disclose (MTD) CPA Scaling Analysis</text>')

    # Gridlines
    for i in range(6):
        v = i * 0.2
        y_pos = margin_top + plot_h - (v / y_max) * plot_h
        svg.append(f'<line x1="{margin_left}" y1="{y_pos}" x2="{margin_left+plot_w}" y2="{y_pos}" stroke="#ecf0f1" stroke-width="1.5"/>')
        svg.append(f'<text x="{margin_left-10}" y="{y_pos+4}" text-anchor="end" font-size="11" fill="#7f8c8d">{v:.1f}</text>')

    # Axes
    svg.append(f'<line x1="{margin_left}" y1="{margin_top+plot_h}" x2="{margin_left+plot_w}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')
    svg.append(f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')

    # Lines & Points
    t_coords = []
    g_coords = []
    for idx, n in enumerate(trace_counts):
        cx = margin_left + (idx / (num_pts - 1)) * plot_w
        cy_t = margin_top + plot_h - (true_vals[idx] / y_max) * plot_h
        cy_g = margin_top + plot_h - (ghost_vals[idx] / y_max) * plot_h
        t_coords.append((cx, cy_t, true_vals[idx]))
        g_coords.append((cx, cy_g, ghost_vals[idx]))
        svg.append(f'<text x="{cx}" y="{margin_top+plot_h+20}" text-anchor="middle" font-size="11" fill="#34495e">{n}</text>')

    t_pts = " ".join([f"{cx},{cy}" for cx, cy, _ in t_coords])
    g_pts = " ".join([f"{cx},{cy}" for cx, cy, _ in g_coords])

    svg.append(f'<polyline points="{t_pts}" fill="none" stroke="#27ae60" stroke-width="3"/>')
    svg.append(f'<polyline points="{g_pts}" fill="none" stroke="#e74c3c" stroke-width="2" stroke-dasharray="5,5"/>')

    for cx, cy, val in t_coords:
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="5" fill="#27ae60" stroke="#ffffff" stroke-width="1.5"/>')
        svg.append(f'<text x="{cx}" y="{cy-8}" text-anchor="middle" font-size="10" font-weight="bold" fill="#27ae60">{val:.2f}</text>')

    for cx, cy, val in g_coords:
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="4" fill="#e74c3c"/>')

    # Legend
    svg.append(f'<circle cx="{margin_left+20}" cy="{margin_top+20}" r="5" fill="#27ae60"/>')
    svg.append(f'<text x="{margin_left+35}" y="{margin_top+24}" font-size="11" fill="#2c3e50">True Key Peak Correlation |r|</text>')
    svg.append(f'<line x1="{margin_left+210}" y1="{margin_top+20}" x2="{margin_left+235}" y2="{margin_top+20}" stroke="#e74c3c" stroke-width="2" stroke-dasharray="4,4"/>')
    svg.append(f'<text x="{margin_left+245}" y="{margin_top+24}" font-size="11" fill="#2c3e50">Highest Ghost Candidate Correlation</text>')

    svg.append(f'<text x="{width/2}" y="{height-10}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e">Trace Count (Measurements / N)</text>')
    svg.append(f'<text x="25" y="{margin_top+plot_h/2}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e" transform="rotate(-90 25 {margin_top+plot_h/2})">Pearson Correlation |r|</text>')
    svg.append('</svg>')

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))

def save_svg_correlation_plot(correlations: List[float], true_key: int, output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    width, height = 800, 420
    margin_left, margin_bottom, margin_top, margin_right = 80, 60, 50, 40
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    abs_corrs = [abs(c) for c in correlations]
    max_c = max(abs_corrs) if max(abs_corrs) > 0 else 1.0
    y_max = max(max_c * 1.25, 0.5)

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="background-color:#ffffff; font-family:Arial,sans-serif;">']
    svg.append(f'<text x="{width/2}" y="30" text-anchor="middle" font-size="16" font-weight="bold" fill="#2c3e50">Correlation Power Analysis (CPA) vs Key Hypotheses</text>')

    for i in range(6):
        v = (y_max / 5) * i
        y_pos = margin_top + plot_h - (v / y_max) * plot_h
        svg.append(f'<line x1="{margin_left}" y1="{y_pos}" x2="{margin_left+plot_w}" y2="{y_pos}" stroke="#ecf0f1" stroke-width="1.5"/>')
        svg.append(f'<text x="{margin_left-10}" y="{y_pos+4}" text-anchor="end" font-size="11" fill="#7f8c8d">{v:.2f}</text>')

    svg.append(f'<line x1="{margin_left}" y1="{margin_top+plot_h}" x2="{margin_left+plot_w}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')
    svg.append(f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')

    for k in range(256):
        if k == true_key:
            continue
        cx = margin_left + (k / 255.0) * plot_w
        val = abs_corrs[k]
        cy = margin_top + plot_h - (val / y_max) * plot_h
        svg.append(f'<line x1="{cx}" y1="{margin_top+plot_h}" x2="{cx}" y2="{cy}" stroke="#95a5a6" stroke-width="1.5" opacity="0.6"/>')

    tk_x = margin_left + (true_key / 255.0) * plot_w
    tk_val = abs_corrs[true_key]
    tk_y = margin_top + plot_h - (tk_val / y_max) * plot_h
    svg.append(f'<line x1="{tk_x}" y1="{margin_top+plot_h}" x2="{tk_x}" y2="{tk_y}" stroke="#e74c3c" stroke-width="3"/>')
    svg.append(f'<circle cx="{tk_x}" cy="{tk_y}" r="6" fill="#e74c3c" stroke="#ffffff" stroke-width="2"/>')
    svg.append(f'<text x="{tk_x}" y="{tk_y-12}" text-anchor="middle" font-size="12" font-weight="bold" fill="#c0392b">True Key: 0x{true_key:02X} (|r|={tk_val:.3f})</text>')

    for x_tick in [0, 64, 128, 192, 255]:
        tx = margin_left + (x_tick / 255.0) * plot_w
        svg.append(f'<text x="{tx}" y="{margin_top+plot_h+20}" text-anchor="middle" font-size="11" fill="#34495e">0x{x_tick:02X}</text>')

    svg.append(f'<text x="{width/2}" y="{height-10}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e">Candidate Key Hypothesis (0x00 - 0xFF)</text>')
    svg.append(f'<text x="25" y="{margin_top+plot_h/2}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e" transform="rotate(-90 25 {margin_top+plot_h/2})">Absolute Pearson Correlation |r|</text>')
    svg.append('</svg>')

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))

def save_svg_noise_sensitivity_plot(noise_levels: List[float], peak_corrs: List[float], avg_corrs: List[float], output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    width, height = 750, 400
    margin_left, margin_bottom, margin_top, margin_right = 80, 60, 50, 40
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    max_n = max(noise_levels) if noise_levels else 3.0
    y_max = 1.0

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="background-color:#ffffff; font-family:Arial,sans-serif;">']
    svg.append(f'<text x="{width/2}" y="30" text-anchor="middle" font-size="15" font-weight="bold" fill="#2c3e50">Side-Channel Leakage Detection vs Simulated Measurement Noise</text>')

    for i in range(6):
        v = i * 0.2
        y_pos = margin_top + plot_h - (v / y_max) * plot_h
        svg.append(f'<line x1="{margin_left}" y1="{y_pos}" x2="{margin_left+plot_w}" y2="{y_pos}" stroke="#ecf0f1" stroke-width="1.5"/>')
        svg.append(f'<text x="{margin_left-10}" y="{y_pos+4}" text-anchor="end" font-size="11" fill="#7f8c8d">{v:.1f}</text>')

    svg.append(f'<line x1="{margin_left}" y1="{margin_top+plot_h}" x2="{margin_left+plot_w}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')
    svg.append(f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')

    peak_coords = []
    for n, p in zip(noise_levels, peak_corrs):
        cx = margin_left + (n / max_n) * plot_w
        cy = margin_top + plot_h - (p / y_max) * plot_h
        peak_coords.append((cx, cy, p, n))

    peak_pts = " ".join([f"{cx},{cy}" for cx, cy, _, _ in peak_coords])
    svg.append(f'<polyline points="{peak_pts}" fill="none" stroke="#27ae60" stroke-width="3"/>')
    for cx, cy, p, _ in peak_coords:
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="5" fill="#27ae60" stroke="#ffffff" stroke-width="1.5"/>')
        svg.append(f'<text x="{cx}" y="{cy-8}" text-anchor="middle" font-size="10" font-weight="bold" fill="#27ae60">{p:.2f}</text>')

    avg_coords = []
    for n, a in zip(noise_levels, avg_corrs):
        cx = margin_left + (n / max_n) * plot_w
        cy = margin_top + plot_h - (a / y_max) * plot_h
        avg_coords.append((cx, cy, a, n))

    avg_pts = " ".join([f"{cx},{cy}" for cx, cy, _, _ in avg_coords])
    svg.append(f'<polyline points="{avg_pts}" fill="none" stroke="#e67e22" stroke-width="2" stroke-dasharray="5,5"/>')
    for cx, cy, a, n in avg_coords:
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="4" fill="#e67e22"/>')
        svg.append(f'<text x="{cx}" y="{margin_top+plot_h+20}" text-anchor="middle" font-size="11" fill="#34495e">sigma={n}</text>')

    svg.append(f'<circle cx="{margin_left+20}" cy="{margin_top+20}" r="5" fill="#27ae60"/>')
    svg.append(f'<text x="{margin_left+35}" y="{margin_top+24}" font-size="11" fill="#2c3e50">True Key Correlation (|r|)</text>')
    svg.append(f'<line x1="{margin_left+190}" y1="{margin_top+20}" x2="{margin_left+215}" y2="{margin_top+20}" stroke="#e67e22" stroke-width="2" stroke-dasharray="4,4"/>')
    svg.append(f'<text x="{margin_left+225}" y="{margin_top+24}" font-size="11" fill="#2c3e50">Mean Noise Floor</text>')

    svg.append(f'<text x="{width/2}" y="{height-10}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e">Simulated Gaussian Noise (sigma)</text>')
    svg.append(f'<text x="25" y="{margin_top+plot_h/2}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e" transform="rotate(-90 25 {margin_top+plot_h/2})">Pearson Correlation |r|</text>')
    svg.append('</svg>')

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))

def execute_leakage_analysis(
    num_traces: int = 1000,
    true_key: int = 0x5C,
    noise_sigma: float = 0.5,
    csv_out: str = "reports/leakage_results.csv",
    plot_dir: str = "side_channel/plots"
):
    os.makedirs(plot_dir, exist_ok=True)
    os.makedirs(os.path.dirname(csv_out), exist_ok=True)

    print("==========================================================")
    print("      RTL-HAWK SIMULATED SIDE-CHANNEL CPA ANALYSIS        ")
    print("==========================================================")
    print(f"[*] Trace count       : {num_traces}")
    print(f"[*] Target Secret Key : 0x{true_key:02X}")
    print(f"[*] Noise Level (sigma) : {noise_sigma}")

    plaintexts, clean_traces, noisy_traces = generate_multi_trace_dataset(
        num_traces=num_traces,
        key=true_key,
        noise_sigma=noise_sigma,
        seed=42
    )

    correlations = run_correlation_attack(plaintexts, noisy_traces, target_cycle_index=0)
    abs_corrs = [abs(c) for c in correlations]
    best_candidate = int(abs_corrs.index(max(abs_corrs)))
    best_corr = correlations[best_candidate]
    true_key_corr = correlations[true_key]

    print(f"[+] Peak Correlation Candidate : 0x{best_candidate:02X} (|r| = {abs(best_corr):.4f})")
    print(f"[+] True Secret Key            : 0x{true_key:02X} (|r| = {abs(true_key_corr):.4f})")
    print(f"[+] Key Recovery Status        : {'SUCCESS' if best_candidate == true_key else 'FAILED'}")
    print("----------------------------------------------------------")

    # Export leakage_results.csv
    with open(csv_out, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["key_guess_hex", "key_guess_dec", "correlation", "abs_correlation", "is_true_key"])
        for k in range(256):
            writer.writerow([
                f"0x{k:02X}",
                k,
                f"{correlations[k]:.6f}",
                f"{abs(correlations[k]):.6f}",
                1 if k == true_key else 0
            ])
    print(f"[+] Exported 256 hypothesis correlation scores to {csv_out}")

    # Plot 1: CPA Correlation vs Key Hypotheses
    save_svg_correlation_plot(correlations, true_key, os.path.join(plot_dir, "correlation_vs_key.svg"))

    # Plot 2: Measurements to Disclose (MTD) Curve
    print("[*] Running MTD (Measurements to Disclose) Scaling Sweep [50 -> 2,000 traces]...")
    mtd_results = run_mtd_scaling_sweep(true_key=true_key, trace_counts=[50, 100, 250, 500, 1000, 2000], noise_sigma=noise_sigma)
    save_svg_mtd_curve(mtd_results, os.path.join(plot_dir, "mtd_curve.svg"))
    print(f"[+] Saved MTD Scaling Curve -> {os.path.join(plot_dir, 'mtd_curve.svg')}")

    # Plot 3: Expanded Noise Sweep (0.0 to 3.0)
    noise_levels = [0.0, 0.5, 1.0, 2.0, 3.0]
    peak_corrs = []
    avg_corrs = []
    for n in noise_levels:
        _, _, n_traces = generate_multi_trace_dataset(num_traces=num_traces, key=true_key, noise_sigma=n, seed=42)
        n_corrs = run_correlation_attack(plaintexts, n_traces, target_cycle_index=0)
        peak_corrs.append(abs(n_corrs[true_key]))
        avg_corrs.append(sum(abs(c) for c in n_corrs) / len(n_corrs))

    save_svg_noise_sensitivity_plot(noise_levels, peak_corrs, avg_corrs, os.path.join(plot_dir, "noise_sensitivity.svg"))
    print(f"[+] Saved Expanded Noise Sensitivity Plot -> {os.path.join(plot_dir, 'noise_sensitivity.svg')}")

if __name__ == "__main__":
    execute_leakage_analysis()
