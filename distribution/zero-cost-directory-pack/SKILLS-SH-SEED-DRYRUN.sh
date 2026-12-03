#!/usr/bin/env bash
# Directory 6 of 6. skills.sh QA seed list.
# Repo-scoped v1.4 verification: exact token on skills/*/SKILL.md in this checkout.
# The eight listed rows are the Funnel v3 p9 exact installs=1 set (that file calls the rule v1.3).
# v1.4 keeps that exact token rule and scopes the count to this repository.
# Default is dry-run. --execute-qa-seed is the only path that runs npx.
# QA seed = 1. It is excluded from demand.
# This script never sends a payment demand.
# Contact: contact@neomorphic.io

set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
MODE="dry-run"

if [[ $# -gt 1 ]]; then
  echo "usage: $0 [--dry-run|--execute-qa-seed]" >&2
  exit 2
fi
if [[ $# -eq 1 ]]; then
  case "$1" in
    --dry-run) MODE="dry-run" ;;
    --execute-qa-seed) MODE="execute-qa-seed" ;;
    *)
      echo "usage: $0 [--dry-run|--execute-qa-seed]" >&2
      exit 2
      ;;
  esac
fi

LISTED=(
  agent-surface-budget-audit
  company-enrich
  repo-security-scan
  schema-generate
  transaction-receipt
  wallet-enrich
  wallet-policy-safety
  web-extract
)

MIT_ACTIONS=(
  a2a-card-lint
  acp-feed-lint
  agent-storefront-lint
  mcp-registry-lint
  mcp-wire-check
  x402-cors-and-tags-check
  x402-wire-watch
)

is_listed() {
  local name="$1"
  local item
  for item in "${LISTED[@]}"; do
    if [[ "$item" == "$name" ]]; then
      return 0
    fi
  done
  return 1
}

is_mit_action() {
  local name="$1"
  local item
  for item in "${MIT_ACTIONS[@]}"; do
    if [[ "$item" == "$name" ]]; then
      return 0
    fi
  done
  return 1
}

skill_name() {
  local file="$1"
  awk '
    BEGIN { front = 0 }
    /^---$/ { front++; next }
    front == 1 && /^name:/ {
      sub(/^name:[[:space:]]*/, "")
      gsub(/^["'\'']|["'\'']$/, "")
      print
      exit
    }
  ' "$file"
}

declare -a FOUND=()
while IFS= read -r skill_md; do
  dir=$(basename "$(dirname "$skill_md")")
  parsed=$(skill_name "$skill_md")
  if [[ -z "$parsed" ]]; then
    echo "exact token miss: $dir has no SKILL.md name" >&2
    exit 2
  fi
  if [[ "$parsed" != "$dir" ]]; then
    echo "exact token miss: directory $dir name $parsed" >&2
    exit 2
  fi
  FOUND+=("$dir")
done < <(find "$ROOT/skills" -mindepth 2 -maxdepth 2 -name SKILL.md | sort)

if [[ ${#FOUND[@]} -ne 29 ]]; then
  echo "expected 29 skill directories on this checkout, found ${#FOUND[@]}" >&2
  exit 2
fi

for item in "${LISTED[@]}"; do
  present=0
  for dir in "${FOUND[@]}"; do
    if [[ "$dir" == "$item" ]]; then
      present=1
    fi
  done
  if [[ "$present" -ne 1 ]]; then
    echo "listed skill missing from checkout: $item" >&2
    exit 2
  fi
done

declare -a UNLISTED=()
for dir in "${FOUND[@]}"; do
  if ! is_listed "$dir"; then
    UNLISTED+=("$dir")
  fi
done

if [[ ${#UNLISTED[@]} -ne 21 ]]; then
  echo "expected 21 unlisted skills, found ${#UNLISTED[@]}" >&2
  exit 2
fi

for item in "${MIT_ACTIONS[@]}"; do
  if ! printf '%s\n' "${UNLISTED[@]}" | grep -qx "$item"; then
    echo "MIT action not in the unlisted set: $item" >&2
    exit 2
  fi
done

declare -a ORDER=()
for item in "${MIT_ACTIONS[@]}"; do
  ORDER+=("$item")
done
for dir in "${UNLISTED[@]}"; do
  if ! is_mit_action "$dir"; then
    ORDER+=("$dir")
  fi
done

if [[ ${#ORDER[@]} -ne 21 ]]; then
  echo "seed order length ${#ORDER[@]} is not 21" >&2
  exit 2
fi

echo "mode: $MODE"
echo "verification: repo-scoped-v1.4"
echo "exact_token: directory name equals SKILL.md name"
echo "skills_on_checkout: ${#FOUND[@]}"
echo "listed_exact_installs_1: ${#LISTED[@]}"
echo "unlisted: ${#UNLISTED[@]}"
echo "QA seed = 1. It is excluded from demand."
echo "This script never sends a payment demand."
echo "mit_action 1 a2a-card-lint seed=yes"
echo "mit_action 2 acp-feed-lint seed=yes"
echo "mit_action 3 agent-storefront-lint seed=yes"
echo "mit_action 4 mcp-registry-lint seed=yes"
echo "mit_action 5 mcp-wire-check seed=yes"
echo "mit_action 6 x402-cors-and-tags-check seed=yes"
echo "mit_action 7 x402-wire-watch seed=yes"
echo "mit_action 8 x402-bazaar-check seed=no reason=not_a_skill_directory_on_main"

index=1
for name in "${ORDER[@]}"; do
  group="other"
  if is_mit_action "$name"; then
    group="mit-action"
  fi
  printf 'seed %02d %s group=%s qa_seed=1\n' "$index" "$name" "$group"
  cmd=(npx skills add epistemedeus/x402-data-gateway-skills --skill "$name" --yes)
  if [[ "$MODE" == "dry-run" ]]; then
    printf 'would_run:'
    printf ' %q' "${cmd[@]}"
    printf '\n'
  else
    printf 'run:'
    printf ' %q' "${cmd[@]}"
    printf '\n'
    "${cmd[@]}"
  fi
  index=$((index + 1))
done
