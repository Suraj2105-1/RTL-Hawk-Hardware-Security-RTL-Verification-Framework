# RTL-Hawk Hardware & Verification Architecture

## 1. System Overview

RTL-Hawk provides an end-to-end security verification architecture targeting cryptographic register-transfer level (RTL) designs. The framework operates on three tightly-coupled layers:
1. **RTL Hardware Core Layer**: SystemVerilog hardware descriptions of cryptographic datapaths, S-box primitives, fault injection wrappers, and mitigation logic.
2. **Fault Injection Layer**: Parameterized fault campaign generators capable of injecting transient and permanent fault models (bit flips, stuck-at-0, stuck-at-1) with cycle-accurate timing.
3. **Side-Channel Simulation Layer**: Cycle-accurate switching-activity extraction and Pearson Correlation Power Analysis (CPA) to evaluate data-dependent power proxy leakage.

---

## 2. Hardware Datapath

```
                         SECRET KEY
                             │
                             ▼
                     ┌──────────────┐
                     │ Key Register │
                     └──────┬───────┘
                            │
                            ▼
PLAINTEXT ───────► ┌──────────────────┐
                   │ Crypto RTL Core  │
                   │                  │
                   │ Substitution     │
                   │ Key Mixing       │
                   │ State Register   │
                   └────────┬─────────┘
                            │
                     ┌──────▼──────┐
                     │ Fault Model │
                     └──────┬──────┘
                            │
             ┌──────────────┼──────────────┐
             ▼              ▼              ▼
        Bit Flip       Stuck-at-0     Stuck-at-1
             │              │              │
             └──────────────┼──────────────┘
                            ▼
                      Faulty Output
                            │
                 ┌──────────┴──────────┐
                 ▼                     ▼
          Fault Analysis         Toggle Analysis
                 │                     │
                 ▼                     ▼
       Detection / Differential    Simulated Trace
             Analysis                   │
                                       ▼
                               Correlation Analysis
                                       │
                                       ▼
                                Leakage Assessment
```

### 2.1 Datapath Stages
1. **Key Mixing (Round 0)**:
   $$\text{State}_{\text{in}} = \text{Plaintext} \oplus \text{SecretKey}$$
2. **State Register**:
   Synchronous latch on `posedge clk` when `start = 1`.
3. **Fault Injection Unit (`faultable_state.sv`)**:
   Enables runtime physical fault emulation on targeted state bits without perturbing golden design logic.
4. **Nonlinear Substitution (`crypto_sbox.sv`)**:
   Deterministic 8-bit non-linear substitution box providing cryptographic confusion.
5. **Output Key Mixing & Ciphertext Register**:
   $$\text{Ciphertext} = \text{Substituted} \oplus \text{SecretKey}$$

---

## 3. Module Specifications

### `rtl/crypto_sbox.sv`
- **Interface**: `in_data [7:0]`, `out_data [7:0]`
- **Description**: Implements deterministic non-linear substitution. For values in lookup table $[0x00 \dots 0x0F]$, maps to fixed non-linear byte values; for higher values, applies affine default transformation `in_data ^ 0xA5`.

### `rtl/faultable_state.sv`
- **Interface**:
  - `state_in [7:0]`
  - `fault_enable`
  - `fault_type [1:0]` (`01`: Bit-flip, `10`: Stuck-at-0, `11`: Stuck-at-1)
  - `fault_bit [2:0]`
  - `state_out [7:0]`

### `rtl/crypto_core.sv`
- **Interface**: `clk`, `rst`, `start`, `plaintext [7:0]`, `key [7:0]`, `fault_enable`, `fault_type [1:0]`, `fault_bit [2:0]`, `ciphertext [7:0]`, `valid`.
- **Latency**: 2 clock cycles per encryption block.

### `rtl/crypto_mitigated.sv`
- **Interface**: Includes all standard ports plus `fault_detected` alarm flag.
- **Architecture**: Dual-channel spatial redundancy and online parity verification. Suppresses ciphertext output ($0x00$) and asserts alarm if internal states diverge.
