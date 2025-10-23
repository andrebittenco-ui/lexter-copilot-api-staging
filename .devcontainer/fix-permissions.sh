#!/bin/bash

echo "🔧 Fixing all file permissions in the project..."

# Fix project file permissions
if [ -d "/workspaces/lexter-copilot-api" ]; then
    sudo chown -R vscode:vscode /workspaces/lexter-copilot-api
    echo "✅ Project file permissions fixed"
else
    echo "❌ Project directory not found at /workspaces/lexter-copilot-api"
    echo "ℹ️  Current directory: $(pwd)"
    echo "ℹ️  Available directories:"
    ls -la /workspaces/ 2>/dev/null || echo "   /workspaces/ not found"
fi

# Fix git permissions
if [ -d ".git" ]; then
    echo "🔧 Fixing Git permissions..."

    # Fix ownership of all git files
    sudo chown -R vscode:vscode .git

    # Fix ownership of git hooks if they exist
    if [ -d ".git/hooks" ]; then
        sudo chown -R vscode:vscode .git/hooks
        sudo chmod +x .git/hooks/* 2>/dev/null || true
    fi

    # Fix ownership of git configuration files
    sudo chown vscode:vscode .gitconfig 2>/dev/null || true
    sudo chown vscode:vscode .gitignore 2>/dev/null || true

    echo "✅ Git permissions fixed"
else
    echo "ℹ️  No .git directory found in current location"
fi

echo ""
echo "🎉 All permissions fixed!"
echo "💡 You can now run formatting/linting commands without permission errors."
