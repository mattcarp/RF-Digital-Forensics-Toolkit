#!/usr/bin/env bash
# Mac Mini Setup Script for RF Digital Forensics Toolkit
# Implements steps from MAC_MINI_DEPLOYMENT.md
# - Installs Python deps
# - Installs Node deps (root and kenneth-websdr)
# - Installs SDR drivers if Homebrew is available (SDRplay + HackRF)

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")"/.. && pwd)"
cd "$ROOT_DIR"

echo "============================================================"
echo " RF Digital Forensics Toolkit - Mac Mini Setup"
echo "============================================================"
echo "Project root: $ROOT_DIR"

# 1) Python dependencies
echo "\n[1/4] Installing Python dependencies (requirements.txt) ..."
if command -v python3 >/dev/null 2>&1; then
  python3 -m pip install --upgrade pip
  python3 -m pip install -r requirements.txt
else
  echo "ERROR: python3 not found. Please install Python 3 and re-run."
  exit 1
fi

# 2) Node.js dependencies (root)
echo "\n[2/4] Installing Node.js dependencies in project root ..."
if command -v npm >/dev/null 2>&1; then
  npm install || true
else
  echo "WARNING: npm not found. Skipping root npm install. Install Node.js >= 20 to proceed."
fi

# 3) Node.js dependencies (kenneth-websdr)
echo "\n[3/4] Installing Node.js dependencies for kenneth-websdr ..."
if command -v npm >/dev/null 2>&1; then
  if [ -f "$ROOT_DIR/kenneth-websdr/package.json" ]; then
    pushd "$ROOT_DIR/kenneth-websdr" >/dev/null
    # Use .nvmrc if available
    if command -v nvm >/dev/null 2>&1 && [ -f .nvmrc ]; then
      echo "Using Node version from .nvmrc ..."
      nvm install
      nvm use
    fi
    npm install
    popd >/dev/null
  else
    echo "WARNING: kenneth-websdr not found; skipping."
  fi
else
  echo "WARNING: npm not found. Skipping kenneth-websdr npm install."
fi

# 4) SDR drivers via Homebrew (optional)
echo "\n[4/4] Checking for Homebrew to install SDR drivers (optional) ..."
if command -v brew >/dev/null 2>&1; then
  echo "Installing/upgrading SDR formulae (this may take a while) ..."
  brew update || true
  brew install soapysdr soapysdrplay3 hackrf || true
  echo "\nVerifying SDR detection (SoapySDRUtil --find):"
  if command -v SoapySDRUtil >/dev/null 2>&1; then
    SoapySDRUtil --find || true
  else
    echo "SoapySDRUtil not found; soapysdr may not have installed correctly."
  fi
else
  echo "Homebrew not found; skipping SDR driver installation. Install from https://brew.sh/ and re-run if needed."
fi

cat <<EOM
\nSetup completed.
Next steps:
- Start the API server:   ./start_api.sh
- Start the frontend:     ./scripts/start_frontend.sh

Access Points after start:
- API Docs:     http://localhost:8000/docs
- Frontend UI:  http://localhost:4000
EOM
