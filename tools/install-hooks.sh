#!/usr/bin/env bash
# Installs a pre-commit hook that
#   1. blocks commits that fail the public-safety check, and
#   2. refreshes the README status table and stages it with the commit.
set -euo pipefail
cd "$(dirname "$0")/.."
HOOK=.git/hooks/pre-commit
cat > "$HOOK" <<'EOF'
#!/usr/bin/env bash
set -e
python3 tools/lint-public.py
python3 tools/status.py --write-readme >/dev/null
git add README.md
EOF
chmod +x "$HOOK"
echo "installed $HOOK"
