#!/bin/bash

echo "🚀 Setting up development container..."

# Make this script executable
chmod +x .devcontainer/setup.sh
chmod +x .devcontainer/fix-permissions.sh

# Install essential tools
echo "📦 Installing essential tools..."
npm install -g aws-cdk
pip install pre-commit

# Create symbolic links for AWS and SSH configurations
echo "🔗 Setting up AWS and SSH configurations..."
sudo ln -sf /home/vscode/.aws /root/.aws 2>/dev/null || true
sudo ln -sf /home/vscode/.ssh /root/.ssh 2>/dev/null || true

# Fix all file permissions using the comprehensive script
echo "🔧 Fixing file permissions..."
.devcontainer/fix-permissions.sh

# Add helper function to ~/.bashrc for fixing permissions
if ! grep -q "fix-permissions()" ~/.bashrc; then
    echo "" >> ~/.bashrc
    echo "# Helper function to fix all permissions" >> ~/.bashrc
    echo "fix-permissions() {" >> ~/.bashrc
    echo "    .devcontainer/fix-permissions.sh" >> ~/.bashrc
    echo "}" >> ~/.bashrc
fi

# Verify Git configuration
echo "🔍 Verifying Git configuration..."
if git config --global user.name && git config --global user.email; then
    echo "✅ Git user identity is configured:"
    echo "   Name: $(git config --global user.name)"
    echo "   Email: $(git config --global user.email)"
else
    echo "⚠️  Git user identity not configured. Please run:"
    echo "   git config --global user.name \"Your Name\""
    echo "   git config --global user.email \"your.email@example.com\""
fi

echo ""
echo "🎉 Development container setup complete!"
echo ""
echo "🚀 Quick start commands:"
echo "1. make dev"
echo "2. make shell"
echo "3. make install"
echo ""
echo "💡 Additional setup options:"
echo "- AWS SSO: aws configure sso --no-browser"
echo "- GitHub CLI: gh auth login"
echo "- Permission issues: run fix-permissions"
