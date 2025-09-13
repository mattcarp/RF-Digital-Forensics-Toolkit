#!/bin/bash

# Setup Node LTS with NVM for RF Digital Forensics Toolkit
# This ensures you're always on the latest stable Node version

echo "═══════════════════════════════════════════════════════════"
echo "  Node.js LTS Setup for RF Digital Forensics Toolkit"
echo "═══════════════════════════════════════════════════════════"
echo ""

# Load NVM
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"

echo "📍 Current Node version: $(node --version)"
echo ""

# Get latest LTS version
echo "🔍 Checking latest LTS version..."
LATEST_LTS=$(nvm version-remote --lts)
echo "   Latest LTS: $LATEST_LTS"
echo ""

# Install latest LTS
echo "📦 Installing Node.js $LATEST_LTS..."
nvm install --lts
echo ""

# Set as default
echo "⚙️  Setting $LATEST_LTS as default..."
nvm alias default lts/*
nvm use default
echo ""

# Verify installation
echo "✅ Verification:"
echo "   Node: $(node --version)"
echo "   NPM: $(npm --version)"
echo "   Path: $(which node)"
echo ""

# Update shell configuration
echo "🔧 Updating shell configuration..."

# Check if NVM is already in .zshrc
if ! grep -q "NVM_DIR" ~/.zshrc; then
    echo "" >> ~/.zshrc
    echo "# NVM Configuration" >> ~/.zshrc
    echo 'export NVM_DIR="$HOME/.nvm"' >> ~/.zshrc
    echo '[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"' >> ~/.zshrc
    echo '[ -s "$NVM_DIR/bash_completion" ] && \. "$NVM_DIR/bash_completion"' >> ~/.zshrc
    echo "   Added NVM to ~/.zshrc"
else
    echo "   NVM already configured in ~/.zshrc"
fi

# Also update .bash_profile for compatibility
if ! grep -q "NVM_DIR" ~/.bash_profile 2>/dev/null; then
    echo "" >> ~/.bash_profile
    echo "# NVM Configuration" >> ~/.bash_profile
    echo 'export NVM_DIR="$HOME/.nvm"' >> ~/.bash_profile
    echo '[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"' >> ~/.bash_profile
    echo '[ -s "$NVM_DIR/bash_completion" ] && \. "$NVM_DIR/bash_completion"' >> ~/.bash_profile
    echo "   Added NVM to ~/.bash_profile"
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  Setup Complete!"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "📌 Next steps:"
echo "   1. Run: source ~/.zshrc"
echo "   2. Verify: node --version"
echo "   3. Install Playwright: cd $(pwd) && npm install"
echo ""
echo "💡 You're now on the latest Node.js LTS!"
echo "   This will be your system default going forward."
echo ""
