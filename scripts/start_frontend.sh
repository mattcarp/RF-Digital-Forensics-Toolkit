#!/usr/bin/env bash
# Start the Next.js frontend (kenneth-websdr) on port 4000
# Implements steps from MAC_MINI_DEPLOYMENT.md

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")"/.. && pwd)"
KEN_DIR="$ROOT_DIR/kenneth-websdr"

if [ ! -d "$KEN_DIR" ]; then
  echo "ERROR: Directory not found: $KEN_DIR"
  exit 1
fi

cd "$KEN_DIR"

echo "============================================================"
echo " RF Digital Forensics Toolkit - Frontend"
echo "============================================================"
echo "Project: $KEN_DIR"

if ! command -v npm >/dev/null 2>&1; then
  echo "ERROR: npm not found. Please install Node.js >= 20 (see .nvmrc) and re-run."
  exit 1
fi

# Prefer nvm if available and .nvmrc present
if command -v nvm >/dev/null 2>&1 && [ -f .nvmrc ]; then
  echo "Using Node version from .nvmrc ..."
  nvm install
  nvm use
fi

# Install deps (idempotent)
echo "\n[1/2] Installing dependencies ..."
npm install

# Build and start
echo "\n[2/2] Building production build ..."
npm run build

# Check if port 4000 is free
if lsof -i :4000 >/dev/null 2>&1; then
  echo "\nWARNING: Port 4000 appears to be in use."
  echo "Please free the port or modify scripts/start_frontend.sh to use another port."
  exit 1
fi

echo "\nStarting Next.js on http://localhost:4000 ..."
echo "Press Ctrl+C to stop."
npm start
