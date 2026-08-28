# RTL-Hawk
### Fault Injection & Simulated Side-Channel Vulnerability Analysis of Cryptographic RTL

> **Automated RTL security verification using fault campaigns, multi-register switching-activity analysis, and statistical leakage detection.**

RTL-Hawk is an experimental hardware-security verification framework designed to analyze the resilience of cryptographic RTL designs against simulated fault-injection attacks and data-dependent switching-activity power leakage.

The framework bridges **conventional Design Verification (DV)** and **hardware security engineering** by pairing SystemVerilog hardware descriptions with automated differential fault campaigns and Pearson Correlation Power Analysis (CPA).

> [!NOTE]
> **Methodological Scope**: The side-channel component models RTL multi-register switching activity as a simulated dynamic power proxy. It demonstrates mathematical and algorithmic leakage analysis without claiming physical silicon oscilloscope measurements.

---

## 1. System Architecture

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

---

## 2. Experimental Verifications & Upgrades

### Layer 1: SystemVerilog Hardware Core & Testbenches
- **`crypto_sbox.sv`**: 8-bit non-linear substitution box primitive.
- **`faultable_state.sv`**: Hardware fault injection unit supporting Bit-Flip, Stuck-at-0, and Stuck-at-1 models.
- **`crypto_core.sv`**: Synchronous 2-stage datapath ($P \oplus K \to \text{StateReg} \to \text{SBox} \to C$).
- **`crypto_mitigated.sv`**: Fault-hardened design with dual-rail spatial redundancy and real-time alarm detection.
- **`fault_tb.sv`**: Parameterized testbench supporting runtime CLI arguments via `$value$plusargs`.

### Layer 2: Automated Fault Campaign & SDC Elimination
- **Total Injections**: 384 experiments across 96 parameter configurations and multiple plaintexts.
- **Corrupted Output Rate**: $66.67\%$ in unmitigated baseline.
- **Silent Data Corruption (SDC)**: Drops from **$66.67\%$** in baseline down to **$0.00\%$** under dual-path mitigation.

### Layer 3: True Signal-Level Transition Power Proxy & CPA
- **Multi-Register Switching Extraction**: Calculates cycle-by-cycle bit transitions ($\Delta 0 \to 1, \Delta 1 \to 0$) across `state_reg`, `substituted`, and `ciphertext` nets.
- **Pearson CPA Key Recovery**: Successfully extracts secret key `0x5C` with peak correlation $|r| = 0.9714$ (vs noise floor $|r| \approx 0.03$).
- **Measurements to Disclose (MTD) Curve**: Sweeps $N = 50 \to 2,000$ traces, quantifying minimum observation thresholds for full key candidate separation.
- **Noise Robustness Sweep**: Evaluates correlation peak retention across Gaussian noise levels $\sigma \in [0.0, 0.5, 1.0, 2.0, 3.0]$.

---

## 3. Directory Structure

```
rtl-hawk/
├── rtl/
│   ├── crypto_sbox.sv         # 8-bit nonlinear substitution box primitive
│   ├── crypto_core.sv         # Baseline cryptographic datapath with state register
│   ├── faultable_state.sv     # Dedicated fault-injection state module
│   └── crypto_mitigated.sv    # Fault-resistant variant with dual-path redundancy
├── tb/
│   ├── crypto_tb.sv           # Baseline functional verification & VCD waveform testbench
│   ├── fault_tb.sv            # Parameterized fault testbench with plusargs support
│   └── mitigation_tb.sv       # Verification testbench for fault detection alarm logic
├── fault_injection/
│   ├── injector.py            # Fault campaign generation and execution orchestrator
│   ├── campaign.py            # Batch fault campaign runner with SDC metric tracking
│   ├── analyzer.py            # Differential fault analyzer and mitigation comparison
│   └── results/               # Campaign logs
├── side_channel/
│   ├── trace_generator.py     # Multi-register signal transition toggle extractor
│   ├── correlation.py         # Pearson CPA engine, MTD scaling & noise sweeps
│   └── plots/                 # Exported publication-quality SVG visual charts
├── simulation/
│   ├── normal.vcd             # Baseline golden waveform
│   └── fault.vcd              # Faulted simulation waveform
├── reports/
│   ├── fault_results.csv      # Detailed fault experiment outcome logs
│   ├── leakage_results.csv    # Correlation coefficients across all 256 key hypotheses
│   └── mitigation_results.csv # Pre- vs Post-mitigation detection & SDC metrics
├── docs/
│   ├── architecture.md        # Hardware architecture, datapath, and register specifications
│   └── methodology.md         # Fault models, toggle power modeling & CPA mathematics
├── scripts/
│   ├── run_simulation.ps1     # Automated PowerShell script for Icarus Verilog & GTKWave
│   ├── run_campaign.ps1       # Automated fault campaign and side-channel runner
│   ├── execute_all.py         # Direct Python master verification runner
│   └── run_all.py             # Cross-platform runner
├── .gitignore
├── README.md
└── LICENSE
```

---

## 4. Quick Start & Execution

### Master Execution (All 5 Phases)
```powershell
python scripts/execute_all.py
```

### Modular Step-by-Step Execution
```powershell
# 1. Run Fault Injection Campaign
python fault_injection/campaign.py

# 2. Analyze Fault Statistics, SDC & Mitigation
python fault_injection/analyzer.py

# 3. Model Multi-Register Switching Activity
python side_channel/trace_generator.py

# 4. Run CPA Attack, MTD Curve & Noise Sweeps
python side_channel/correlation.py
```

---

## 5. Summary of Security Verification Metrics

| Verification Domain | Metric | Baseline (Unmitigated) | Hardened (Mitigated) |
| :--- | :--- | :--- | :--- |
| **Fault Injection** | Output Corruption Rate | 66.67% | 66.67% |
| **Fault Injection** | Security Alarm Rate | 0.00% | **66.67%** (100% of faults alarmed) |
| **Fault Injection** | Silent Data Corruption (SDC) | 66.67% | **0.00%** (0 escapes) |
| **Side-Channel (CPA)** | Target Secret Key | 0x5C | 0x5C |
| **Side-Channel (CPA)** | Peak Pearson Correlation $|r|$ | **0.9714** | High-Confidence Separation |
| **Side-Channel (CPA)** | MTD Threshold ($N$) | $\sim 100$ traces | Full Candidate Separation |

---

## Author
**Suraj Mudenur**  
*B.Tech – Mathematics & Computing*  
Interested in hardware security, RTL verification, formal methods, and secure system design.
