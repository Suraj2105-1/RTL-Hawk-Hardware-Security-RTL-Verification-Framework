# RTL-Hawk Verification & Security Analysis Methodology

## 1. Fault Injection Methodology

### 1.1 Fault Models
RTL-Hawk models physical hardware fault injection attacks (such as clock glitching, voltage glitching, or localized EM/laser pulses) at the RTL abstraction level:
1. **Bit-Flip Model ($M_1$)**:
   Inverts a specific bit at a designated clock cycle:
   $$\text{State}'[b] = \neg \text{State}[b]$$
2. **Stuck-at-0 Model ($M_2$)**:
   Forces bit line to logic low:
   $$\text{State}'[b] = 0$$
3. **Stuck-at-1 Model ($M_3$)**:
   Forces bit line to logic high:
   $$\text{State}'[b] = 1$$

### 1.2 Campaign Exploration Space
A campaign systematically evaluates the cartesian product of:
$$\mathcal{C} = \text{FaultTypes} \times \text{StateBits [0..7]} \times \text{CycleTimings [1..4]} \times \text{InputVectors}$$

### 1.3 Differential Fault Metrics
- **Hamming Distance**:
  $$HD(C_{\text{expected}}, C_{\text{faulty}}) = HW(C_{\text{expected}} \oplus C_{\text{faulty}})$$
- **Fault Detection Rate**:
  $$DR = \frac{\sum \text{Detected Corruptions}}{\text{Total Injected Faults}} \times 100\%$$

---

## 2. Simulated Side-Channel Power Modeling

### 2.1 Switching Activity Power Proxy
CMOS dynamic power dissipation is governed by capacitive charging during state transitions:
$$P_{\text{dynamic}} \propto \alpha C_L V_{dd}^2 f$$

In RTL simulation, switching activity is modeled via the toggle count between consecutive clock cycles:
$$T(t) = HW(S(t) \oplus S(t-1))$$

### 2.2 Measurement Noise Model
To mimic real-world oscilloscope measurement noise, Gaussian perturbation is added:
$$T_{\text{measured}}(t) = T(t) + \mathcal{N}(0, \sigma^2)$$

---

## 3. Correlation Power Analysis (CPA) Theory

### 3.1 Intermediate Hypothesis
For each encryption trace $i$ with plaintext $P_i$ and candidate key guess $K_g \in [0x00 \dots 0xFF]$, the hypothetical intermediate power consumption is modeled as:
$$V_i(K_g) = HW(\text{SBox}(P_i \oplus K_g))$$

### 3.2 Pearson Correlation Coefficient
The correlation between hypothetical intermediate values $V(K_g)$ and the observed toggle trace column $T$ across $N$ traces is computed as:
$$r(K_g) = \frac{\sum_{i=1}^N (V_i(K_g) - \bar{V}(K_g)) \cdot (T_i - \bar{T})}{\sqrt{\sum_{i=1}^N (V_i(K_g) - \bar{V}(K_g))^2 \cdot \sum_{i=1}^N (T_i - \bar{T})^2}}$$

The key hypothesis maximizing $|r(K_g)|$ corresponds to the extracted secret key:
$$K_{\text{candidate}} = \arg\max_{K_g} |r(K_g)|$$
