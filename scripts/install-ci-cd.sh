#!/bin/bash
# Install RF Digital Forensics CI/CD pipeline to any project
# Usage: ./install-ci-cd.sh [project-directory]

set -e

TARGET_DIR=${1:-.}
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
TEMPLATE_DIR="$(dirname "$SCRIPT_DIR")/.github"

echo "🚀 Installing CI/CD pipeline to: $TARGET_DIR"

# Validate target directory
if [ ! -d "$TARGET_DIR" ]; then
    echo "❌ Error: Directory $TARGET_DIR does not exist"
    exit 1
fi

cd "$TARGET_DIR"

# Check if it's a git repo
if [ ! -d ".git" ]; then
    echo "⚠️  Warning: Not a git repository. Initialize with 'git init' first."
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Create directories
echo "📁 Creating directories..."
mkdir -p .github/workflows
mkdir -p docs

# Copy workflow files
echo "📋 Copying workflow files..."
cp "$TEMPLATE_DIR/workflows/ci.yml" .github/workflows/
cp "$TEMPLATE_DIR/workflows/security.yml" .github/workflows/
cp "$TEMPLATE_DIR/workflows/ai-review.yml" .github/workflows/
cp "$TEMPLATE_DIR/workflows/auto-fix.yml" .github/workflows/
cp "$TEMPLATE_DIR/workflows/README.md" .github/workflows/
cp "$TEMPLATE_DIR/dependabot.yml" .github/

# Copy config files
echo "⚙️  Copying config files..."
cp "$(dirname "$SCRIPT_DIR")/pytest.ini" .
cp "$(dirname "$SCRIPT_DIR")/docs/CI-CD-SETUP.md" docs/

# Summary
echo ""
echo "✅ CI/CD pipeline installed successfully!"
echo ""
echo "📦 Files added:"
echo "  - .github/workflows/ci.yml"
echo "  - .github/workflows/security.yml"
echo "  - .github/workflows/ai-review.yml"
echo "  - .github/workflows/auto-fix.yml"
echo "  - .github/workflows/README.md"
echo "  - .github/dependabot.yml"
echo "  - pytest.ini"
echo "  - docs/CI-CD-SETUP.md"
echo ""
echo "📝 Next steps:"
echo "  1. Review and customize workflows for your project"
echo "  2. git add .github/ pytest.ini docs/CI-CD-SETUP.md"
echo "  3. git commit -m 'feat: add CI/CD pipeline'"
echo "  4. git push"
echo ""
echo "📚 See docs/CI-CD-SETUP.md for configuration options"
echo ""
echo "💡 Tip: Update pytest.ini test paths if your project structure differs"
