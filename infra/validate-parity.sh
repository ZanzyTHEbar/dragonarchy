#!/usr/bin/env bash
#
# validate-parity — Check Ansible + chezmoi parity for a host
#
# Usage: ./infra/validate-parity.sh --host <hostname>
#
# Checks static control-plane coverage for an active inventory host.
# Read-only; success is not proof of behavioral parity.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

HOST_NAME=""

usage() {
    echo "Usage: $0 --host <hostname>" >&2
    exit 2
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --host)
            HOST_NAME="${2:-}"
            shift 2
            ;;
        *)
            usage
            ;;
    esac
done

if [[ -z "${HOST_NAME}" ]]; then
    usage
fi

ANSIBLE_DIR="${SCRIPT_DIR}/ansible"
INVENTORY="${ANSIBLE_DIR}/inventory/hosts.yml"

ERRORS=0
WARNINGS=0

error() {
    echo "  [FAIL] $*" >&2
    ERRORS=$((ERRORS + 1))
}

warn() {
    echo "  [WARN] $*" >&2
    WARNINGS=$((WARNINGS + 1))
}

ok() {
    echo "  [OK]   $*"
}

# ---------------------------------------------------------------------------
# Section 1: Ansible inventory validation
# ---------------------------------------------------------------------------

echo "==> Ansible parity check for host '${HOST_NAME}'"

if ! command -v ansible-inventory >/dev/null 2>&1; then
    error "ansible-inventory not found"
    exit 1
fi

# Use one snapshot for exact group membership and effective variables. Ansible
# handles both file- and directory-form host_vars and their precedence.
if ! INVENTORY_JSON=$(ANSIBLE_CONFIG="${ANSIBLE_DIR}/ansible.cfg" \
    ANSIBLE_INVENTORY_ANY_UNPARSED_IS_FAILED=True \
    ansible-inventory -i "${INVENTORY}" --playbook-dir "${ANSIBLE_DIR}/playbooks" --list); then
    error "Failed to list Ansible inventory: ${INVENTORY}"
    exit 1
fi

if ! inventory_fields=$(python3 -c '
import json
import sys


def object_value(value, name):
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    return value


def names(value, name):
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item or any(c.isspace() for c in item)
        for item in value
    ):
        raise ValueError(f"{name} must be a list of names")
    return value


target = sys.argv[1]
parents = {}
groups = set()

try:
    data = object_value(json.load(sys.stdin), "inventory")
    meta = object_value(data.get("_meta"), "_meta")
    hostvars = object_value(meta.get("hostvars"), "_meta.hostvars")
    for name, group in data.items():
        if name == "_meta":
            continue
        group = object_value(group, name)
        if target in names(group.get("hosts", []), f"{name}.hosts"):
            groups.add(name)
        for child in names(group.get("children", []), f"{name}.children"):
            parents.setdefault(child, set()).add(name)

    if not groups:
        raise ValueError(f"Host {target!r} not found in inventory")

    # Ansible omits hostvars entries for hosts with no effective variables.
    variables = object_value(hostvars.get(target, {}), f"variables for {target}")
    for key in ("host_capabilities", "host_gpu_stack"):
        if key in variables:
            values = " ".join(names(variables[key], key))
            print(f"{key}={values}")
except ValueError as exc:
    sys.exit(str(exc))

pending = list(groups)
while pending:
    group = pending.pop()
    for parent in parents.get(group, set()):
        if parent not in groups:
            groups.add(parent)
            pending.append(parent)

print("groups=" + " ".join(sorted(groups)))
' "${HOST_NAME}" <<< "${INVENTORY_JSON}"); then
    error "Failed to resolve Ansible inventory for '${HOST_NAME}'"
    exit 1
fi

ok "Host '${HOST_NAME}' exists in inventory"
declared_caps=()
gpu_stack=()
inventory_groups=()
capabilities_declared=false
while IFS='=' read -r field values; do
    case "${field}" in
        host_capabilities)
            capabilities_declared=true
            read -r -a declared_caps <<< "${values}"
            ok "Capabilities declared: ${values:-none}"
            ;;
        host_gpu_stack)
            read -r -a gpu_stack <<< "${values}"
            ok "GPU stack: ${values:-none}"
            ;;
        groups)
            read -r -a inventory_groups <<< "${values}"
            ok "Inventory groups: ${values}"
            ;;
    esac
done <<< "${inventory_fields}"
if [[ "${capabilities_declared}" == false ]]; then
    warn "No capabilities declared for host"
fi

# ---------------------------------------------------------------------------
# Section 2: Ansible role coverage
# ---------------------------------------------------------------------------

echo ""
echo "==> Ansible role coverage"

# Determine which playbooks apply to this host
SITE_PLAYBOOK="${REPO_ROOT}/infra/ansible/playbooks/site.yml"

if [[ ! -f "${SITE_PLAYBOOK}" ]]; then
    error "site.yml not found"
else
    ok "site.yml exists"
fi

# Check that expected role directories exist
EXPECTED_ROLES=(
    common base packages users
    sddm hyprland
    resolved
)

add_expected_role() {
    local role="$1"
    local existing_role
    for existing_role in "${EXPECTED_ROLES[@]}"; do
        [[ "${existing_role}" == "${role}" ]] && return 0
    done
    EXPECTED_ROLES+=("${role}")
}

# Add GPU roles based on GPU stack
for gpu in "${gpu_stack[@]}"; do
    gpu_normalized="${gpu,,}"
    gpu_normalized="${gpu_normalized//-/_}"
    case "${gpu_normalized}" in
        amd|amd_gpu) add_expected_role amd_gpu ;;
        nvidia) add_expected_role nvidia ;;
        intel|intel_gpu) add_expected_role intel_gpu ;;
    esac
done

# Add capability-based roles
for cap in "${declared_caps[@]}"; do
    case "${cap}" in
        tlp) add_expected_role tlp ;;
        fingerprint) add_expected_role fingerprint ;;
        asus) add_expected_role asus_laptop ;;
        hibernation) add_expected_role hibernation ;;
        aio-cooler) add_expected_role aio-cooler ;;
        v4l2loopback) add_expected_role v4l2loopback ;;
        power_sleep) add_expected_role power_sleep ;;
        iwd) add_expected_role iwd ;;
        networkmanager) add_expected_role networkmanager ;;
        acpi_wakeup) add_expected_role acpi_wakeup ;;
    esac
done

# Add roles applied by inventory group membership.
for group in "${inventory_groups[@]}"; do
    case "${group}" in
        tlp) add_expected_role tlp ;;
        fingerprint) add_expected_role fingerprint ;;
        asus) add_expected_role asus_laptop ;;
        hibernation) add_expected_role hibernation ;;
        aio_cooler) add_expected_role aio-cooler ;;
        v4l2loopback) add_expected_role v4l2loopback ;;
        amd_gpu) add_expected_role amd_gpu ;;
        nvidia) add_expected_role nvidia ;;
        intel_gpu) add_expected_role intel_gpu ;;
        sddm) add_expected_role sddm ;;
        hyprland) add_expected_role hyprland ;;
        resolved) add_expected_role resolved ;;
        power_sleep) add_expected_role power_sleep ;;
        iwd) add_expected_role iwd ;;
        networkmanager) add_expected_role networkmanager ;;
        acpi_wakeup) add_expected_role acpi_wakeup ;;
    esac
done

for role in "${EXPECTED_ROLES[@]}"; do
    role_dir="${REPO_ROOT}/infra/ansible/roles/${role}"
    if [[ ! -d "${role_dir}" ]]; then
        error "Missing role: ${role}"
    else
        ok "Role exists: ${role}"
    fi
done

# ---------------------------------------------------------------------------
# Section 3: Chezmoi manifest validation
# ---------------------------------------------------------------------------

echo ""
echo "==> Chezmoi manifest parity"

MANIFEST_DIR="${REPO_ROOT}/infra/chezmoi/manifests"
MANIFEST_COUNT=0

if [[ ! -d "${MANIFEST_DIR}" ]]; then
    error "Manifest directory not found: ${MANIFEST_DIR}"
else
    for manifest in "${MANIFEST_DIR}"/*.manifest; do
        [[ -f "${manifest}" ]] || continue
        MANIFEST_COUNT=$((MANIFEST_COUNT + 1))
        manifest_name=$(basename "${manifest}")
        ok "Manifest: ${manifest_name}"

        # Validate manifest entries point to existing sources
        while IFS='|' read -r mode source_rel _dest_rel; do
            [[ -z "${mode}" ]] && continue
            [[ "${mode}" =~ ^# ]] && continue
            [[ "${mode}" == "exclude" ]] && continue

            source_rel="${source_rel//__HOST__/${HOST_NAME}}"

            if [[ -n "${source_rel}" ]]; then
                source_abs="${REPO_ROOT}/${source_rel}"
                if [[ ! -e "${source_abs}" ]]; then
                    if [[ "${mode}" == "required" ]]; then
                        error "Required source missing: ${source_rel}"
                    elif [[ "${source_rel}" == hosts/*/dotfiles/* ]]; then
                        ok "Optional host overlay absent: ${source_rel}"
                    else
                        warn "Optional source missing: ${source_rel}"
                    fi
                fi
            fi
        done < "${manifest}"
    done
fi

if [[ ${MANIFEST_COUNT} -eq 0 ]]; then
    error "No manifests found"
else
    ok "${MANIFEST_COUNT} manifest(s) validated"
fi

# ---------------------------------------------------------------------------
# Section 4: Managed entrypoint check
# ---------------------------------------------------------------------------

echo ""
echo "==> Managed entrypoint check"

if [[ -f "${REPO_ROOT}/install" ]]; then
    ok "./install entrypoint exists"
else
    error "Missing ./install entrypoint"
fi

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

echo ""
echo "==> Summary for host '${HOST_NAME}'"
echo "    Errors:   ${ERRORS}"
echo "    Warnings: ${WARNINGS}"

if [[ ${ERRORS} -gt 0 ]]; then
    echo "    Result:   FAILED"
    exit 1
elif [[ ${WARNINGS} -gt 0 ]]; then
    echo "    Result:   PASSED WITH WARNINGS"
    exit 0
else
    echo "    Result:   PASSED"
    exit 0
fi
