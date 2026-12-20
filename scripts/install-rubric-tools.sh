#!/usr/bin/env bash
# Install the analysis tools rubric's tests run, at the versions rubric pins, into one folder.
# Usage: scripts/install-rubric-tools.sh [DIR]   (default: $RUBRIC_TOOLS, else ~/.cache/rubric-tools)
# Prints nothing on success; put DIR/bin first on PATH (make rubric-test does). Safe to rerun: a tool whose
# pinned version is already in DIR is skipped. Needs curl, tar, sha256sum or shasum, uv and npm.
set -euo pipefail

GITLEAKS=8.30.1
SEMGREP=1.186.0
OSV_SCANNER=2.7.1
DIFF_COVER=12.0.0
LIZARD=1.26.1
JSCPD=5.4.3
OASDIFF=1.42.0
BUF=1.76.0
GRAPHQL_INSPECTOR=8.0.0
PRE_COMMIT=4.2.0
LYCHEE=0.24.2
MARKDOWNLINT_CLI2=0.24.2
MERMAID_CLI=12.2.0
BACKLOG_MD=2.0.0
TIKI=0.6.1

dir=${1:-${RUBRIC_TOOLS:-$HOME/.cache/rubric-tools}}
bin=$dir/bin
stamps=$dir/installed
mkdir -p "$bin" "$stamps"

case "$(uname -s)" in
  Linux) os=linux; Os=Linux ;;
  Darwin) os=darwin; Os=Darwin ;;
  *) echo "install-rubric-tools: unsupported OS $(uname -s)" >&2; exit 1 ;;
esac
case "$(uname -m)" in
  x86_64 | amd64) arch=amd64; gl_arch=x64; buf_arch=x86_64; ly_arch=x86_64 ;;
  aarch64 | arm64) arch=arm64; gl_arch=arm64; buf_arch=$([ "$os" = linux ] && echo aarch64 || echo arm64); ly_arch=aarch64 ;;
  *) echo "install-rubric-tools: unsupported CPU $(uname -m)" >&2; exit 1 ;;
esac

# installed NAME VERSION: true when this pinned version is already installed
installed() { [ -e "$stamps/$1-$2" ]; }
stamp() { rm -f "$stamps/$1"-*; touch "$stamps/$1-$2"; }
fetch() { curl -fsSL --retry 3 -o "$2" "$1"; }

gh=https://github.com
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

if ! installed gitleaks "$GITLEAKS"; then
  fetch "$gh/gitleaks/gitleaks/releases/download/v$GITLEAKS/gitleaks_${GITLEAKS}_${os}_${gl_arch}.tar.gz" "$tmp/gl.tgz"
  tar -xzf "$tmp/gl.tgz" -C "$tmp" gitleaks
  install -m 755 "$tmp/gitleaks" "$bin/gitleaks"
  stamp gitleaks "$GITLEAKS"
fi

# lychee: a release binary, checked against the sha256 its release page lists for each asset
if ! installed lychee "$LYCHEE"; then
  ly_target=$ly_arch-$([ "$os" = linux ] && echo unknown-linux-gnu || echo apple-darwin)
  case "$ly_target" in
    x86_64-unknown-linux-gnu) ly_sum=1f4e0ef7f6554a6ed33dd7ac144fb2e1bbed98598e7af973042fc5cd43951c9a ;;
    aarch64-unknown-linux-gnu) ly_sum=91a7bd65685da41b90ccb9bc867a3d649a7818042dae04ff405e55a25bddee4c ;;
    x86_64-apple-darwin) ly_sum=887503a9cff667d322b8d0892b40bf49976eb9507af8483220a3706cdad55978 ;;
    aarch64-apple-darwin) ly_sum=c9d3740ea2d891854d37116c9fba840f37b6e7c89d330e7db84ac333631c4977 ;;
  esac
  fetch "$gh/lycheeverse/lychee/releases/download/lychee-v$LYCHEE/lychee-$ly_target.tar.gz" "$tmp/ly.tgz"
  got=$( (sha256sum "$tmp/ly.tgz" 2>/dev/null || shasum -a 256 "$tmp/ly.tgz") | cut -d' ' -f1)
  if [ "$got" != "$ly_sum" ]; then
    echo "install-rubric-tools: lychee-$ly_target.tar.gz has sha256 $got, expected $ly_sum" >&2
    exit 1
  fi
  mkdir -p "$tmp/ly"
  tar -xzf "$tmp/ly.tgz" -C "$tmp/ly" --strip-components=1
  install -m 755 "$(find "$tmp/ly" -type f -name lychee | head -n 1)" "$bin/lychee"
  stamp lychee "$LYCHEE"
fi

# tiki: a release binary, checked against the sha256 its release's checksums.txt lists for each asset
if ! installed tiki "$TIKI"; then
  case "${os}_$arch" in
    linux_amd64) tiki_sum=60eba0dc7a60feb73961321cde1c39608597dea74ed24edf3b8ced0006c4569a ;;
    linux_arm64) tiki_sum=5424732775d113df0a3720cba2eebd5f3301589ca0c932bb4ee398a76ebb516b ;;
    darwin_amd64) tiki_sum=678f17b5a45dcd5dff0b770182dfb574fcb8a75aa5494dd0764eef14631e1a7c ;;
    darwin_arm64) tiki_sum=14122f90e27bb3bc97753dfe4aeeae2fc97d0bda9e391085ce86d2772a2e3603 ;;
  esac
  fetch "$gh/boolean-maybe/tiki/releases/download/v$TIKI/tiki_${TIKI}_${os}_$arch.tar.gz" "$tmp/tiki.tgz"
  got=$( (sha256sum "$tmp/tiki.tgz" 2>/dev/null || shasum -a 256 "$tmp/tiki.tgz") | cut -d' ' -f1)
  if [ "$got" != "$tiki_sum" ]; then
    echo "install-rubric-tools: tiki_${TIKI}_${os}_$arch.tar.gz has sha256 $got, expected $tiki_sum" >&2
    exit 1
  fi
  mkdir -p "$tmp/tiki"
  tar -xzf "$tmp/tiki.tgz" -C "$tmp/tiki"
  install -m 755 "$(find "$tmp/tiki" -type f -name tiki | head -n 1)" "$bin/tiki"
  stamp tiki "$TIKI"
fi

if ! installed osv-scanner "$OSV_SCANNER"; then
  fetch "$gh/google/osv-scanner/releases/download/v$OSV_SCANNER/osv-scanner_${os}_${arch}" "$tmp/osv"
  install -m 755 "$tmp/osv" "$bin/osv-scanner"
  stamp osv-scanner "$OSV_SCANNER"
fi

if ! installed oasdiff "$OASDIFF"; then
  oas_arch=$([ "$os" = darwin ] && echo all || echo "$arch")
  fetch "$gh/oasdiff/oasdiff/releases/download/v$OASDIFF/oasdiff_${OASDIFF}_${os}_${oas_arch}.tar.gz" "$tmp/oas.tgz"
  tar -xzf "$tmp/oas.tgz" -C "$tmp" oasdiff
  install -m 755 "$tmp/oasdiff" "$bin/oasdiff"
  stamp oasdiff "$OASDIFF"
fi

if ! installed buf "$BUF"; then
  fetch "$gh/bufbuild/buf/releases/download/v$BUF/buf-$Os-$buf_arch" "$tmp/buf"
  install -m 755 "$tmp/buf" "$bin/buf"
  stamp buf "$BUF"
fi

# Python tools: one uv tool environment each, their entry points linked into bin
for spec in "semgrep $SEMGREP" "diff-cover $DIFF_COVER" "lizard $LIZARD" "pre-commit $PRE_COMMIT"; do
  set -- $spec
  if ! installed "$1" "$2"; then
    UV_TOOL_DIR=$dir/uv-tools UV_TOOL_BIN_DIR=$bin uv tool install -q --force "$1==$2"
    stamp "$1" "$2"
  fi
done

# Node tools: one npm prefix, their bins linked into bin
node_pins="jscpd@$JSCPD @graphql-inspector/cli@$GRAPHQL_INSPECTOR markdownlint-cli2@$MARKDOWNLINT_CLI2"
node_pins="$node_pins @mermaid-js/mermaid-cli@$MERMAID_CLI backlog.md@$BACKLOG_MD"
node_key="$JSCPD-$GRAPHQL_INSPECTOR-$MARKDOWNLINT_CLI2-$MERMAID_CLI-$BACKLOG_MD"
if ! installed node "$node_key"; then
  npm install --silent --no-audit --no-fund --prefix "$dir/node" $node_pins graphql@16
  ln -sf "$dir/node/node_modules/.bin/jscpd" "$bin/jscpd"
  ln -sf "$dir/node/node_modules/.bin/graphql-inspector" "$bin/graphql-inspector"
  ln -sf "$dir/node/node_modules/.bin/markdownlint-cli2" "$bin/markdownlint-cli2"
  ln -sf "$dir/node/node_modules/.bin/mmdc" "$bin/mmdc"
  ln -sf "$dir/node/node_modules/.bin/backlog" "$bin/backlog"
  # npm 11 skips puppeteer's postinstall, so fetch the browser mmdc renders with here
  (cd "$dir/node" && node node_modules/puppeteer/install.mjs >/dev/null)
  stamp node "$node_key"
fi
