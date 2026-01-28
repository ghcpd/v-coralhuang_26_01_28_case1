#!/usr/bin/env pwsh
# Test runner script for UNNEST to FLATTEN transpilation tests
# This script ensures dependencies are installed and runs the test suite

$ErrorActionPreference = "Stop"

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "UNNEST to FLATTEN Test Runner" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is available
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found. Please install Python 3.8 or higher." -ForegroundColor Red
    exit 1
}

Write-Host ""

# Check and install required packages
Write-Host "Checking required packages..." -ForegroundColor Yellow

$missingPackages = @()

# Check sqlglot
try {
    python -c "import sqlglot" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✓ sqlglot installed" -ForegroundColor Green
    } else {
        Write-Host "  ✗ sqlglot not found" -ForegroundColor Red
        $missingPackages += "sqlglot"
    }
} catch {
    Write-Host "  ✗ sqlglot not found" -ForegroundColor Red
    $missingPackages += "sqlglot"
}

# Check pytest
try {
    python -c "import pytest" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✓ pytest installed" -ForegroundColor Green
    } else {
        Write-Host "  ✗ pytest not found" -ForegroundColor Red
        $missingPackages += "pytest"
    }
} catch {
    Write-Host "  ✗ pytest not found" -ForegroundColor Red
    $missingPackages += "pytest"
}

if ($missingPackages.Count -gt 0) {
    Write-Host ""
    Write-Host "Installing missing packages: $($missingPackages -join ', ')" -ForegroundColor Yellow
    python -m pip install $missingPackages
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "✗ Failed to install packages. Please run: pip install $($missingPackages -join ' ')" -ForegroundColor Red
        exit 1
    }
    Write-Host "✓ Packages installed successfully" -ForegroundColor Green
}

Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "Running Test Suite" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# Run pytest with verbose output
python -m pytest test_unnest_flatten.py -v --tb=short

$testExitCode = $LASTEXITCODE

Write-Host ""
if ($testExitCode -eq 0) {
    Write-Host "=====================================" -ForegroundColor Green
    Write-Host "✓ ALL TESTS PASSED" -ForegroundColor Green
    Write-Host "=====================================" -ForegroundColor Green
} else {
    Write-Host "=====================================" -ForegroundColor Red
    Write-Host "✗ TESTS FAILED" -ForegroundColor Red
    Write-Host "=====================================" -ForegroundColor Red
}

exit $testExitCode
