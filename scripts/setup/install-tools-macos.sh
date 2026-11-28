#!/usr/bin/env bash
# Installs `just` and llama.cpp (llama-server, llama-quantize) on Apple silicon from their official
# GitHub release binaries, checksum-verified. Use it when Homebrew would build from source
# (e.g. on macOS 14, where `brew install just` compiles LLVM and Rust for hours).
#   bash scripts/setup/install-tools-macos.sh
# Needs: gh (logged in), shasum. Installs into ~/.local/bin (put it on PATH) and ~/.local/opt.
# Versions are pinned. llama.cpp b11669 is the tag the distil labs skill uses for convert_hf_to_gguf.py.
set -euo pipefail

JUST_VERSION=1.59.0
LLAMA_TAG=b11669

[[ "$(uname -s)-$(uname -m)" == "Darwin-arm64" ]] || { echo "Apple silicon macOS only." >&2; exit 1; }
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
mkdir -p "$HOME/.local/bin" "$HOME/.local/opt"

echo "== just $JUST_VERSION"
tarball="just-$JUST_VERSION-aarch64-apple-darwin.tar.gz"
gh release download "$JUST_VERSION" --repo casey/just -p "$tarball" -p SHA256SUMS -D "$tmp"
(cd "$tmp" && grep " $tarball\$" SHA256SUMS | shasum -a 256 -c -)
mkdir "$tmp/just" && tar -xzf "$tmp/$tarball" -C "$tmp/just"
install -m 755 "$tmp/just/just" "$HOME/.local/bin/just"
"$HOME/.local/bin/just" --version

echo "== llama.cpp $LLAMA_TAG"
tarball="llama-$LLAMA_TAG-bin-macos-arm64.tar.gz"
gh release download "$LLAMA_TAG" --repo ggml-org/llama.cpp -p "$tarball" -D "$tmp"
want="$(gh api "repos/ggml-org/llama.cpp/releases/tags/$LLAMA_TAG" --jq ".assets[] | select(.name==\"$tarball\") | .digest")"
got="sha256:$(shasum -a 256 "$tmp/$tarball" | cut -d' ' -f1)"
[[ -n "$want" && "$want" == "$got" ]] || { echo "Checksum mismatch for $tarball" >&2; exit 1; }
echo "$tarball: OK"
dest="$HOME/.local/opt/llama-$LLAMA_TAG"
rm -rf "$dest" && mkdir -p "$dest" && tar -xzf "$tmp/$tarball" -C "$dest"
bin="$(dirname "$(find "$dest" -name llama-server -type f | head -1)")"
for t in llama-server llama-quantize llama-cli; do
  [[ -f "$bin/$t" ]] && ln -sf "$bin/$t" "$HOME/.local/bin/$t"
done
llama-server --version 2>&1 | tail -2

case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "Add ~/.local/bin to your PATH." ;; esac
echo "Done."
