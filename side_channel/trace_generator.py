"""
==============================================================================
Module: trace_generator.py
Description: True Signal-Level Transition Power Proxy & VCD Parser Engine.
Models CMOS dynamic switching activity by analyzing cycle-by-cycle register
bit transitions (0->1, 1->0) across internal signals:
  - state_reg [7:0]
  - substituted [7:0]
  - ciphertext [7:0]
==============================================================================
"""

import os
import math
import random
from typing import List, Tuple, Dict

# S-Box table matching rtl/crypto_sbox.sv
SBOX_TABLE = {
    0x00: 0x63, 0x01: 0x7c, 0x02: 0x77, 0x03: 0x7b,
    0x04: 0xf2, 0x05: 0x6b, 0x06: 0x6f, 0x07: 0xc5,
    0x08: 0x30, 0x09: 0x01, 0x0a: 0x67, 0x0b: 0x2b,
    0x0c: 0xfe, 0x0d: 0xd7, 0x0e: 0xab, 0x0f: 0x76
}

def sbox_lookup(byte_val: int) -> int:
    byte_val = byte_val & 0xFF
    return SBOX_TABLE.get(byte_val, byte_val ^ 0xA5)

def count_bit_transitions(prev_val: int, curr_val: int, width: int = 8) -> int:
    """Counts bit flips (0->1 and 1->0) between two multi-bit signal states."""
    diff = (prev_val ^ curr_val) & ((1 << width) - 1)
    return bin(diff).count("1")

def simulate_rtl_signal_transitions(plaintext: int, key: int) -> List[Dict[str, int]]:
    """
    Simulates internal RTL register and combinational net values across clock cycles
    matching crypto_core.sv:
    Cycle 0 (Reset): state_reg=0x00, substituted=sbox(0x00), ciphertext=0x00
    Cycle 1 (Start=1, Key Mix): state_reg latches (P^K), sbox evaluates sbox(P^K), ciphertext=0x00
    Cycle 2 (Start=0, Output): state_reg holds, sbox holds, ciphertext latches sbox(P^K)^K
    """
    plaintext = plaintext & 0xFF
    key = key & 0xFF

    st_mix = (plaintext ^ key) & 0xFF
    sub_val = sbox_lookup(st_mix)
    c_out = (sub_val ^ key) & 0xFF

    c0 = {"state_reg": 0x00,   "substituted": sbox_lookup(0x00), "ciphertext": 0x00}
    c1 = {"state_reg": st_mix, "substituted": sub_val,            "ciphertext": 0x00}
    c2 = {"state_reg": st_mix, "substituted": sub_val,            "ciphertext": c_out}

    return [c0, c1, c2]

def extract_switching_trace(cycle_states: List[Dict[str, int]]) -> List[float]:
    """
    Extracts dynamic switching activity by summing all internal register
    transitions across clock cycles: T(t) = sum(HW(Signal_i(t) ^ Signal_i(t-1))).
    """
    trace = []
    signals = ["state_reg", "substituted", "ciphertext"]

    for t in range(1, len(cycle_states)):
        total_toggles = 0
        prev_s = cycle_states[t - 1]
        curr_s = cycle_states[t]

        for sig in signals:
            total_toggles += count_bit_transitions(prev_s[sig], curr_s[sig])

        trace.append(float(total_toggles))

    return trace

def generate_multi_trace_dataset(
    num_traces: int = 1000,
    key: int = 0x5C,
    noise_sigma: float = 0.5,
    seed: int = 42
) -> Tuple[List[int], List[List[float]], List[List[float]]]:
    """
    Generates a full dataset of (Plaintexts, Clean RTL Traces, Noisy Traces).
    """
    random.seed(seed)
    plaintexts = [random.randint(0, 255) for _ in range(num_traces)]

    clean_traces = []
    noisy_traces = []

    for p in plaintexts:
        cycle_states = simulate_rtl_signal_transitions(p, key)
        clean_tr = extract_switching_trace(cycle_states)
        clean_traces.append(clean_tr)

        # Add physical measurement noise model
        noisy_tr = [val + random.gauss(0.0, noise_sigma) for val in clean_tr]
        noisy_traces.append(noisy_tr)

    return plaintexts, clean_traces, noisy_traces

def save_svg_line_chart(trace_data: List[float], title: str, xlabel: str, ylabel: str, output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    width, height = 750, 400
    margin_left, margin_bottom, margin_top, margin_right = 80, 60, 50, 40
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    y_max = max(max(trace_data) * 1.3, 12.0)
    num_points = len(trace_data)
    labels = ["Cycle 1 (Reset->KeyMix)", "Cycle 2 (KeyMix->SBox)", "Cycle 3 (SBox->Ciphertext)"]

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="background-color:#ffffff; font-family:Arial,sans-serif;">']
    svg.append(f'<text x="{width/2}" y="30" text-anchor="middle" font-size="15" font-weight="bold" fill="#2c3e50">{title}</text>')

    # Gridlines
    num_ticks = 6
    for i in range(num_ticks + 1):
        v = (y_max / num_ticks) * i
        y_pos = margin_top + plot_h - (v / y_max) * plot_h
        svg.append(f'<line x1="{margin_left}" y1="{y_pos}" x2="{margin_left+plot_w}" y2="{y_pos}" stroke="#ecf0f1" stroke-width="1.5"/>')
        svg.append(f'<text x="{margin_left-10}" y="{y_pos+4}" text-anchor="end" font-size="11" fill="#7f8c8d">{v:.1f}</text>')

    # Axes
    svg.append(f'<line x1="{margin_left}" y1="{margin_top+plot_h}" x2="{margin_left+plot_w}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')
    svg.append(f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top+plot_h}" stroke="#34495e" stroke-width="2"/>')

    coords = []
    for idx, val in enumerate(trace_data):
        cx = margin_left + (idx + 0.5) * (plot_w / num_points)
        cy = margin_top + plot_h - (val / y_max) * plot_h
        coords.append((cx, cy, val, idx))

    points_str = " ".join([f"{cx},{cy}" for cx, cy, _, _ in coords])
    fill_polygon = f"{coords[0][0]},{margin_top+plot_h} " + points_str + f" {coords[-1][0]},{margin_top+plot_h}"
    svg.append(f'<polygon points="{fill_polygon}" fill="#3498db" opacity="0.25"/>')
    svg.append(f'<polyline points="{points_str}" fill="none" stroke="#2980b9" stroke-width="3"/>')

    for cx, cy, val, idx in coords:
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="#2980b9" stroke="#ffffff" stroke-width="2"/>')
        svg.append(f'<text x="{cx}" y="{cy-12}" text-anchor="middle" font-size="11" font-weight="bold" fill="#1a5276">{val:.1f} toggles</text>')
        lbl = labels[idx] if idx < len(labels) else f"Cycle {idx+1}"
        svg.append(f'<text x="{cx}" y="{margin_top+plot_h+20}" text-anchor="middle" font-size="11" fill="#34495e">{lbl}</text>')

    svg.append(f'<text x="{width/2}" y="{height-10}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e">{xlabel}</text>')
    svg.append(f'<text x="25" y="{margin_top+plot_h/2}" text-anchor="middle" font-size="12" font-weight="bold" fill="#34495e" transform="rotate(-90 25 {margin_top+plot_h/2})">{ylabel}</text>')
    svg.append('</svg>')

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))

def plot_simulated_trace(trace: List[float], plot_path: str = "side_channel/plots/simulated_trace.svg"):
    os.makedirs(os.path.dirname(plot_path), exist_ok=True)
    save_svg_line_chart(
        trace,
        "RTL Switching Activity (Multi-Register Toggle Power Proxy)",
        "Clock Cycle Transition",
        "Total Register Toggles",
        plot_path
    )
    print(f"[+] Saved RTL Signal-Transition Switching Trace -> {plot_path}")

if __name__ == "__main__":
    p_sample, clean_tr, noisy_tr = generate_multi_trace_dataset(num_traces=5, key=0x5C)
    print("[*] Sample Plaintexts:", [f"0x{p:02X}" for p in p_sample])
    print("[*] Sample Extracted RTL Register Toggle Trace:", clean_tr[0])
    plot_simulated_trace(clean_tr[0])
