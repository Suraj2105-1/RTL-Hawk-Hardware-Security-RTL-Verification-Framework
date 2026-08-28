# ==============================================================================
# Script: run_simulation.ps1
# Description: Automated Icarus Verilog compilation, simulation, and GTKWave launcher.
# ==============================================================================

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "         RTL-Hawk Baseline Simulation Runner              " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# Create simulation folder if needed
if (-not (Test-Path "simulation")) {
    New-Item -ItemType Directory -Path "simulation" | Out-Null
}

$iverilogCmd = Get-Command iverilog -ErrorAction SilentlyContinue
$vvpCmd = Get-Command vvp -ErrorAction SilentlyContinue

if ($iverilogCmd -and $vvpCmd) {
    Write-Host "[*] Compiling RTL with Icarus Verilog..." -ForegroundColor Yellow
    iverilog -g2012 -o simulation/crypto_sim rtl/crypto_sbox.sv rtl/faultable_state.sv rtl/crypto_core.sv tb/crypto_tb.sv

    if ($LASTEXITCODE -eq 0) {
        Write-Host "[+] Compilation successful. Executing simulation..." -ForegroundColor Green
        vvp simulation/crypto_sim

        if (Test-Path "simulation/normal.vcd") {
            Write-Host "[+] Generated waveform: simulation/normal.vcd" -ForegroundColor Green
            Write-Host "[*] To view waveform run: gtkwave simulation/normal.vcd" -ForegroundColor Cyan
        }
    } else {
        Write-Host "[!] Icarus Verilog compilation failed." -ForegroundColor Red
    }
} else {
    Write-Host "[!] Icarus Verilog (iverilog/vvp) not found in system PATH." -ForegroundColor Yellow
    Write-Host "[*] Running cycle-accurate Python simulation fallback..." -ForegroundColor Cyan
    python scripts/run_all.py --simulation-only
}
