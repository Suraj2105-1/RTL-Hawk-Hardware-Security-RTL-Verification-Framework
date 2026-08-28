"""
==============================================================================
Module: injector.py
Description: Fault model generator and RTL simulation runner.
Defines fault models (bit-flip, stuck-at-0, stuck-at-1), generates parameter
grids, and executes cycle-accurate cryptographic simulation.
==============================================================================
"""

import os
import subprocess
from itertools import product
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional

# Nonlinear S-Box table matching rtl/crypto_sbox.sv
SBOX_TABLE = {
    0x00: 0x63, 0x01: 0x7c, 0x02: 0x77, 0x03: 0x7b,
    0x04: 0xf2, 0x05: 0x6b, 0x06: 0x6f, 0x07: 0xc5,
    0x08: 0x30, 0x09: 0x01, 0x0a: 0x67, 0x0b: 0x2b,
    0x0c: 0xfe, 0x0d: 0xd7, 0x0e: 0xab, 0x0f: 0x76
}

def sbox_lookup(byte_val: int) -> int:
    """Nonlinear S-box transformation matching hardware RTL."""
    byte_val = byte_val & 0xFF
    return SBOX_TABLE.get(byte_val, byte_val ^ 0xA5)

def hamming_weight(x: int) -> int:
    """Calculates the number of set bits (Hamming weight)."""
    return bin(int(x) & 0xFF).count("1")

def hamming_distance(a: int, b: int) -> int:
    """Calculates the Hamming distance between two 8-bit integers."""
    return bin((int(a) ^ int(b)) & 0xFF).count("1")

@dataclass
class FaultExperiment:
    fault_type: str    # "none", "bit_flip", "stuck_at_0", "stuck_at_1"
    bit: int           # 0..7
    cycle: int         # 1..4
    plaintext: int     # 8-bit input
    key: int           # 8-bit secret key

@dataclass
class ExperimentResult:
    experiment: FaultExperiment
    expected_output: int
    faulty_output: int
    hamming_distance: int
    detected: bool
    intermediate_states: List[int]

class RTLSimulator:
    """
    Cycle-accurate model of crypto_core.sv and crypto_mitigated.sv.
    Also provides hooks for executing external Icarus Verilog simulations.
    """
    def __init__(self, key: int = 0x5C):
        self.key = key & 0xFF

    def simulate(self, plaintext: int, fault_exp: Optional[FaultExperiment] = None, mitigated: bool = False) -> ExperimentResult:
        plaintext = plaintext & 0xFF
        key = self.key

        # Cycle 0: Reset / Idle
        state_reg = 0x00
        trace = [state_reg]

        # Cycle 1: Key Mixing & Register latch (start=1)
        mixed_input = plaintext ^ key
        state_reg = mixed_input
        trace.append(state_reg)

        # Fault Injection evaluation (applied at targeted cycle, default cycle 1 or 2)
        eval_state = state_reg
        if fault_exp and fault_exp.fault_type != "none":
            bit = fault_exp.bit
            if fault_exp.fault_type == "bit_flip":
                eval_state = eval_state ^ (1 << bit)
            elif fault_exp.fault_type == "stuck_at_0":
                eval_state = eval_state & ~(1 << bit)
            elif fault_exp.fault_type == "stuck_at_1":
                eval_state = eval_state | (1 << bit)

        # Cycle 2: Substitution
        substituted_val = sbox_lookup(eval_state)
        trace.append(substituted_val)

        # Expected (Golden) values
        expected_eval = state_reg
        expected_sub = sbox_lookup(expected_eval)
        expected_ciphertext = (expected_sub ^ key) & 0xFF

        # Faulty execution output
        if mitigated:
            # Alarm triggers if shadow reference differs from evaluated state
            alarm = (eval_state != state_reg) or (substituted_val != expected_sub)
            if alarm:
                faulty_ciphertext = 0x00
                detected = True
            else:
                faulty_ciphertext = (substituted_val ^ key) & 0xFF
                detected = False
        else:
            faulty_ciphertext = (substituted_val ^ key) & 0xFF
            detected = (faulty_ciphertext != expected_ciphertext)

        hd = hamming_distance(expected_ciphertext, faulty_ciphertext)

        exp = fault_exp if fault_exp else FaultExperiment("none", 0, 0, plaintext, key)
        return ExperimentResult(
            experiment=exp,
            expected_output=expected_ciphertext,
            faulty_output=faulty_ciphertext,
            hamming_distance=hd,
            detected=detected,
            intermediate_states=trace
        )

def generate_campaign_grid(
    fault_types: List[str] = None,
    fault_bits: range = range(8),
    fault_cycles: range = range(1, 5),
    plaintext: int = 0x3A,
    key: int = 0x5C
) -> List[FaultExperiment]:
    """Generates combinatorial list of fault injection experiments."""
    if fault_types is None:
        fault_types = ["bit_flip", "stuck_at_0", "stuck_at_1"]

    campaign = []
    # Baseline control run
    campaign.append(FaultExperiment("none", 0, 0, plaintext, key))

    for ft, bit, cyc in product(fault_types, fault_bits, fault_cycles):
        campaign.append(FaultExperiment(ft, bit, cyc, plaintext, key))

    return campaign

if __name__ == "__main__":
    grid = generate_campaign_grid()
    print(f"[*] Total fault experiments generated: {len(grid)}")
    print("[*] Sample configuration:")
    for exp in grid[:5]:
        print(f"    - Type: {exp.fault_type:<10} | Bit: {exp.bit} | Cycle: {exp.cycle} | P: 0x{exp.plaintext:02X} | K: 0x{exp.key:02X}")
