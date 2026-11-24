#!/usr/bin/env bash
# Emit a resolved package plan from deps.manifest.toml for automation (Ansible, CI).
#
# Usage:
#   export-package-plan.sh --platform arch --host firedragon --feature-csv hyprland \
#     --groups core_cli,dev,host_firedragon_laptop [--format json]
#
# Requires: yq v4 (mikefarah) and Python 3 (the managed controller interpreter).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Reuse only yq discovery and optional bootstrap, not the legacy query helpers.
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/../lib/manifest-toml.sh"

MANIFEST_FILE="${SCRIPT_DIR}/deps.manifest.toml"
PLATFORM=""
HOST_NAME=""
FEATURE_CSV=""
GROUPS_CSV=""
FORMAT="json"
ALLOW_BOOTSTRAP=1

fail() {
	printf 'export-package-plan: %s\n' "$1" >&2
	exit 1
}

usage() {
	cat <<'EOF'
Usage: export-package-plan.sh --platform <arch|debian> --groups <comma-separated> \
  [--host <name>] [--feature-csv <csv>] [--manifest <path>] [--format json] \
  [--no-bootstrap]

--no-bootstrap refuses to download yq; the caller must provide yq v4.

Outputs JSON with resolved groups, flat lists by manager tier, and ansible_install hints.
EOF
}

while [[ $# -gt 0 ]]; do
	case "$1" in
	--platform | --host | --feature-csv | --groups | --manifest | --format)
		[[ $# -ge 2 ]] || fail "Missing value for $1"
		;;
	esac
	case "$1" in
	--platform)
		PLATFORM="${2:-}"
		shift 2
		;;
	--host)
		HOST_NAME="${2:-}"
		shift 2
		;;
	--feature-csv)
		FEATURE_CSV="${2:-}"
		shift 2
		;;
	--groups)
		GROUPS_CSV="${2:-}"
		shift 2
		;;
	--manifest)
		MANIFEST_FILE="${2:-}"
		shift 2
		;;
	--format)
		FORMAT="${2:-}"
		shift 2
		;;
	--no-bootstrap)
		ALLOW_BOOTSTRAP=0
		shift
		;;
	-h | --help)
		usage
		exit 0
		;;
	*)
		fail "Unknown argument: $1"
		;;
	esac
done

[[ -n "$PLATFORM" && -n "$GROUPS_CSV" ]] || fail "--platform and --groups are required"
[[ -f "$MANIFEST_FILE" ]] || fail "Manifest not found: $MANIFEST_FILE"
[[ "$FORMAT" == "json" ]] || fail "Only --format json is supported"
command -v python3 >/dev/null 2>&1 || fail "python3 is required"

if [[ "$ALLOW_BOOTSTRAP" == "1" ]]; then
	manifest_ensure_yq "$PLATFORM" >/dev/null 2>&1 || true
fi
YQ_BIN=$(manifest_yq_resolve_bin) || fail "yq v4 (mikefarah) is required"
manifest_json=$("$YQ_BIN" -p=toml -o=json eval '.' - < "$MANIFEST_FILE") ||
	fail "Could not decode TOML manifest: $MANIFEST_FILE"

exec python3 -B "${SCRIPT_DIR}/resolve-package-plan.py" \
	"$MANIFEST_FILE" "$PLATFORM" "$HOST_NAME" "$FEATURE_CSV" \
	"$GROUPS_CSV" "${GROUPS_CSV//[[:space:]]/}" <<<"$manifest_json"
