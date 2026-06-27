#!/bin/bash
# setup.sh — configuración inicial del pipeline en Mac
set -e

echo "🔧 Configurando Blog Curator..."

python3 -m venv venv
source venv/bin/activate
pip install --quiet -r requirements.txt
mkdir -p logs

if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "⚠️  Edita .env con:"
    echo "    1. ANTHROPIC_API_KEY (desde console.anthropic.com)"
    echo "    2. NOTION_TOKEN (desde notion.so/my-integrations)"
    echo ""
    echo "    Después, en la database de Notion, click '...' → Connections → agrega tu integración"
    echo ""
    exit 0
fi

PLIST="com.manuel.blog-curator.plist"
DEST="$HOME/Library/LaunchAgents/$PLIST"
mkdir -p "$HOME/Library/LaunchAgents"

sed "s|TU_USUARIO|$(whoami)|g" "$PLIST" > "$DEST"

if launchctl list | grep -q com.manuel.blog-curator; then
    launchctl unload "$DEST" 2>/dev/null || true
fi
launchctl load "$DEST"

echo "✅ Setup completo. El pipeline corre cada lunes a las 7:00 AM."
echo "   Para probar ahora: source venv/bin/activate && python pipeline1.py"
