# ==============================================================================
# Script: run_campaign.ps1
# Description: Automated execution of full fault campaigns, side-channel analysis,
# metric calculations, and plot rendering.
# ==============================================================================

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "          RTL-Hawk Full Security Campaign Suite           " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# Step 1: Run Fault Campaign
Write-Host "`n[Step 1/4] Running Fault Injection Campaign..." -ForegroundColor Yellow
python fault_injection/campaign.py

# Step 2: Analyze Fault Results & Generate Plots
Write-Host "`n[Step 2/4] Analyzing Fault Statistics & Rendering Charts..." -ForegroundColor Yellow
python fault_injection/analyzer.py

# Step 3: Generate Switching Traces
Write-Host "`n[Step 3/4] Modeling RTL Switching Activity Power Proxy..." -ForegroundColor Yellow
python side_channel/trace_generator.py

# Step 4: Run Statistical Correlation Analysis (CPA)
Write-Host "`n[Step 4/4] Executing Correlation Power Analysis (CPA)..." -ForegroundColor Yellow
python side_channel/correlation.py

Write-Host "`n==========================================================" -ForegroundColor Green
Write-Host "   RTL-Hawk Suite Completed Successfully! Check reports/ & side_channel/plots/  " -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Green
