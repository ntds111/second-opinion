#!/usr/bin/env bash
# One-time machine setup for the BBH26 workspace on Arch Linux.
# Run it YOURSELF in a normal terminal: it needs sudo and edits ~/.bashrc (Safe Chain).
#     bash scripts/setup/install-system.sh
# Each step asks before it runs. Re-running is safe.
set -euo pipefail

ask() { local a; read -r -p "$1 [Y/n] " a; [[ -z "$a" || "$a" =~ ^[Yy] ]]; }

echo "== 1/4  Official Arch packages (sudo pacman)"
echo "   tmux fzf just gitleaks, plus gpu-screen-recorder (the backend of your DMS 'screenRecorder' plugin; NVENC on the RTX 3060)"
if ask "Install them?"; then
  sudo pacman -S --needed tmux fzf just gitleaks gpu-screen-recorder
fi

echo
echo "== 2/4  Orca from the AUR (stably-orca-bin)"
echo "   PKGBUILD reviewed 2026-11-26: installs the official GitHub release AppImage (sha256-pinned) into /opt/stably-orca."
echo "   yay will show you the PKGBUILD again; please glance at it."
if ask "Install Orca?"; then
  yay -S --needed stably-orca-bin
fi

echo
echo "== 3/4  Aikido Safe Chain 1.5.30 (blocks malware and packages < 48 h old for npm/npx/pnpm/pip/uv/...)"
echo "   Adds a line to your shell startup files (~/.bashrc etc.) that wraps those package managers."
if ask "Install Safe Chain?"; then
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL https://github.com/AikidoSec/safe-chain/releases/download/1.5.30/install-safe-chain.sh -o "$tmp/install-safe-chain.sh"
  echo "c2e65ef2ae0d51cd120866297089dde88a148a0e8a4816a111c43bd60ab8293d  $tmp/install-safe-chain.sh" | sha256sum -c -
  cp -p ~/.bashrc ~/.bashrc.bak-before-safechain 2>/dev/null || true
  sh "$tmp/install-safe-chain.sh"
  echo "   Restart your terminal, then verify:  npm safe-chain-verify && uv safe-chain-verify"
fi

echo
echo "== 4/4  distil labs CLI (Distil track: fine-tune small models), installed to ~/.local/bin/distil"
echo "   Note: the vendor installer downloads the 'stable' binary over HTTPS but does NOT verify a checksum."
if ask "Install the distil CLI?"; then
  tmp2="$(mktemp -d)"
  curl -fsSL https://cli-assets.distillabs.ai/install.sh -o "$tmp2/install.sh"
  DISTIL_NO_MODIFY_PATH=1 bash "$tmp2/install.sh"
  rm -rf "$tmp2"
  echo "   Next: distil signup   (then: distil skill install, to give Claude Code the distil skill)"
fi

echo
echo "Done. Next: just setup && just doctor, then docs/setup/SETUP.md, section 'Configure Orca'."
