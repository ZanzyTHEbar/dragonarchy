#!/usr/bin/env bash

set -euo pipefail

# Get script directory and source logging utilities
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091  # Runtime-resolved path to logging library
source "${SCRIPT_DIR}/../lib/logging.sh"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/../lib/install-state.sh"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/../lib/platform.sh"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/../lib/hosts.sh"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/../lib/manifest-toml.sh"

# Script directory for consistent script referencing
# Repo root discovery (used for locating hosts/)
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || true)"
if [[ -z "$REPO_ROOT" ]]; then
    REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
fi

# Expected structure:
#   repo_root/
#     hosts/
#     scripts/install/install-deps.sh
HOSTS_DIR="$REPO_ROOT/hosts"

MANIFEST_FILE="${SCRIPT_DIR}/deps.manifest.toml"

# Feature toggles (defaults)
FORCE_CURSOR_INSTALL=false
SKIP_CURSOR_INSTALL=false
KEEP_GIT_HYPRLAND=false
BUNDLE_NAME=""
PKGSOLVE_MODE="strict"
ENABLE_VENDOR_CREATIVE=false

# Internal state
APT_UPDATED=false

# Cached resolved bundle metadata for fast, central membership checks.
declare -A BUNDLE_GROUP_SET=()

# Package manager adapter registry.
declare -A PACKAGE_MANAGER_INSTALLER=(
    [pacman]="install_pacman"
    [paru]="install_paru"
    [apt]="install_apt"
    [script]="install_script"
)

declare -A PACKAGE_MANAGER_SELECTOR=(
    [pacman]="core_cli,legacy_stow,dev,fonts,host_,laptop_power_tlp,hyprland_,sddm,fingerprint,openfortivpn"
    [paru]="gui,fonts,host_,hyprland_"
    [apt]="*"
    [script]="*"
)

manifest_validate() {
    if [[ ! -f "$MANIFEST_FILE" ]]; then
        log_error "Deps manifest not found: $MANIFEST_FILE"
        return 1
    fi
    if ! command -v jq >/dev/null 2>&1; then
        log_error "jq is required on PATH; install it on the controller before continuing"
        return 1
    fi
    manifest_yq_resolve_bin >/dev/null
}

feature_csv_for_host() {
    local host="$1"
    local features=()

    if [[ -n "$host" ]] && is_hyprland_host "$HOSTS_DIR" "$host" 2>/dev/null; then
        features+=("hyprland")
    fi

    if [[ -n "$host" ]] && is_sddm_host "$HOSTS_DIR" "$host" 2>/dev/null; then
        features+=("sddm")
    fi

    if [[ "$ENABLE_VENDOR_CREATIVE" == "true" ]]; then
        features+=("creative_vendor_optin")
    fi

    local platform_features=()
    local platform_feature_csv
    platform_feature_csv="$(platform_feature_csv)" || return 1
    if [[ -n "$platform_feature_csv" ]]; then
        local IFS=','
        read -r -a platform_features <<< "$platform_feature_csv"
        local platform_feature
        for platform_feature in "${platform_features[@]}"; do
            [[ -n "$platform_feature" ]] && features+=("$platform_feature")
        done
    fi

    local joined=""
    local f
    for f in "${features[@]}"; do
        if [[ -z "$joined" ]]; then
            joined="$f"
        else
            joined+=",$f"
        fi
    done

    echo "$joined"
}

current_platform_provider_track() {
    platform_provider_track "$(detect_platform)"
}

pkgsolve_artifact_dir() {
    local host_label="${1:-generic}"
    local bundle_label="${BUNDLE_NAME:-all}"
    if [[ -n "${PKGSOLVE_ARTIFACT_DIR:-}" ]]; then
        printf '%s\n' "$PKGSOLVE_ARTIFACT_DIR"
        return 0
    fi
    printf '%s\n' "${REPO_ROOT}/.artifacts/pkgsolve/debian/${host_label}-${bundle_label}"
}

resolve_pkgsolve_bin() {
    local candidate="${PKGSOLVE_BIN:-}"
    if [[ -n "$candidate" && -x "$candidate" ]]; then
        printf '%s\n' "$candidate"
        return 0
    fi

    if command_exists pkgsolve; then
        command -v pkgsolve
        return 0
    fi

    local repo_bin="${REPO_ROOT}/tools/pkgsolve/target/release/pkgsolve"
    if [[ -x "$repo_bin" ]]; then
        printf '%s\n' "$repo_bin"
        return 0
    fi

    return 1
}

ensure_apt_repositories_updated() {
    if [[ "$APT_UPDATED" == "true" ]]; then
        return 0
    fi

    log_info "Updating apt repositories..."
    sudo env DEBIAN_FRONTEND=noninteractive apt-get update || return 1
    APT_UPDATED=true
}

install_apt_from_plan() {
    local plan_dir="$1"
    local apt_plan_file="${plan_dir}/plan.apt.txt"
    local preferences_file="${plan_dir}/plan.preferences"

    if [[ ! -f "$apt_plan_file" ]]; then
        log_error "APT plan file not found: $apt_plan_file"
        return 1
    fi

    local plan_items=() plan_content
    if ! plan_content=$(awk 'NF { print $0 }' "$apt_plan_file"); then
        log_error "Unable to read verified APT plan: $apt_plan_file"
        return 1
    fi
    [[ -z "$plan_content" ]] || mapfile -t plan_items <<< "$plan_content"
    if [[ ${#plan_items[@]} -eq 0 ]]; then
        log_info "Verified APT plan is empty (nothing to install)"
        return 0
    fi

    local apt_cmd=(
        sudo env DEBIAN_FRONTEND=noninteractive
        apt-get install -y --allow-downgrades
    )
    if [[ -s "$preferences_file" ]]; then
        apt_cmd+=(
            -o "Dir::Etc::preferences=${preferences_file}"
            -o "Dir::Etc::preferencesparts=-"
        )
    fi

    log_info "Installing verified APT plan from ${apt_plan_file}"
    "${apt_cmd[@]}" "${plan_items[@]}"
}

pkgsolve_resolve_and_verify_debian_plan() {
    local host="${1:-}"
    local feature_csv="${2:-}"

    local pkgsolve_bin
    if ! pkgsolve_bin=$(resolve_pkgsolve_bin); then
        log_error "pkgsolve binary not found"
        log_error "Build it first with scripts/tools/build-pkgsolve.sh or set PKGSOLVE_BIN"
        return 1
    fi

    if [[ "$PKGSOLVE_MODE" != "strict" ]]; then
        log_error "Debian --best-effort cannot install a partial selected plan; use strict resolution"
        return 1
    fi
    # The shell's SDDM host override is not understood by pkgsolve's bundle
    # selection. Refuse an active extra APT group rather than omit it.
    if [[ -n "$BUNDLE_NAME" && -n "$host" && -z "${BUNDLE_GROUP_SET[sddm]:-}" ]] \
        && is_sddm_host "$HOSTS_DIR" "$host"; then
        local sddm_packages
        sddm_packages=$(manifest_group_packages "$MANIFEST_FILE" debian apt sddm "$host" "$feature_csv") || return 1
        if [[ -n "$sddm_packages" ]]; then
            log_error "Selected SDDM host override is not in bundle '$BUNDLE_NAME'; pkgsolve cannot resolve that extra APT group"
            return 1
        fi
    fi
    if ! command_exists apt-cache || ! command_exists apt-get; then
        log_error "Debian plan resolution requires apt-cache and apt-get on PATH"
        return 1
    fi
    # This legacy path supports the standard APT lists location only. A package
    # index is necessary, but does not prove all selected repositories are present.
    local index found_index=false
    for index in /var/lib/apt/lists/*_Packages /var/lib/apt/lists/*_Packages.{lz4,gz,xz}; do
        if [[ -f "$index" && -r "$index" && -s "$index" ]]; then
            found_index=true
            break
        fi
    done
    if [[ "$found_index" != "true" ]]; then
        log_error "No readable package index in /var/lib/apt/lists; configure repositories and metadata through the managed owner before retrying (custom lists paths are not supported by this prerequisite)"
        return 1
    fi

    local artifact_root resolve_dir verify_dir
    artifact_root="$(pkgsolve_artifact_dir "${host:-generic}")"
    resolve_dir="${artifact_root}/resolve"
    verify_dir="${artifact_root}/verify"
    mkdir -p "$resolve_dir" "$verify_dir"

    local resolve_args=(
        "$pkgsolve_bin" resolve
        --manifest "$MANIFEST_FILE"
        --platform debian
        --manager apt
        --out "$resolve_dir"
    )
    if [[ -n "$host" ]]; then
        resolve_args+=(--host "$host")
    fi
    if [[ -n "$BUNDLE_NAME" ]]; then
        resolve_args+=(--bundle "$BUNDLE_NAME")
    fi
    local feature
    local IFS=','
    read -r -a feature_list <<< "$feature_csv"
    for feature in "${feature_list[@]}"; do
        [[ -n "$feature" ]] && resolve_args+=(--feature "$feature")
    done

    log_info "Resolving Debian package plan with pkgsolve..."
    if ! "${resolve_args[@]}"; then
        log_error "pkgsolve resolve failed; selected packages or versions may be absent from configured metadata; inspect $resolve_dir"
        return 1
    fi

    log_info "Verifying Debian package plan with pkgsolve..."
    if ! "$pkgsolve_bin" verify --plan "${resolve_dir}/plan.lock.json" --out "$verify_dir"; then
        log_error "pkgsolve verify failed; inspect artifacts under $verify_dir"
        return 1
    fi

    install_apt_from_plan "$verify_dir"
}

# Check if a group should be installed given the active bundle filter.
# Returns 0 (install) if no bundle is active OR the group is in the bundle.
_bundle_allows_group() {
    local group="$1"
    local host="${2:-}"
    [[ -z "$BUNDLE_NAME" ]] && return 0
    if [[ "$group" == "sddm" ]] && [[ -n "$host" ]] && is_sddm_host "$HOSTS_DIR" "$host" >/dev/null 2>&1; then
        return 0
    fi
    [[ -n "${BUNDLE_GROUP_SET[$group]:-}" ]] && return 0
    return 1
}

# Build an in-memory set of groups for the active bundle.
# Empty bundle name => all groups are enabled (legacy default behavior).
load_bundle_group_set() {
    local bundle="$1"

    BUNDLE_GROUP_SET=()
    if [[ -z "$bundle" ]]; then
        return 0
    fi

    local groups=() values
    values=$(manifest_bundle_groups "$MANIFEST_FILE" "$bundle") || return 1
    mapfile -t groups <<< "$values"
    local group
    for group in "${groups[@]}"; do
        [[ -z "$group" ]] && continue
        BUNDLE_GROUP_SET["$group"]=1
    done
}

install_manifest_group() {
    local platform="$1"
    local manager="$2"
    local group="$3"
    local installer_fn="$4"
    local host="${5:-}"
    local feature_csv="${6:-}"

    # Skip groups not in the active bundle (if one is specified)
    if ! _bundle_allows_group "$group" "$host"; then
        log_info "Bundle '${BUNDLE_NAME}' excludes group ${group} (skipping)"
        return 0
    fi

    local pkgs=() values
    values=$(manifest_group_packages "$MANIFEST_FILE" "$platform" "$manager" "$group" "$host" "$feature_csv") || return 1
    [[ -z "$values" ]] || mapfile -t pkgs <<< "$values"

    if [[ ${#pkgs[@]} -eq 0 ]]; then
        log_info "No packages for ${platform}/${manager}/${group} (skipping)"
        return 0
    fi

    # Backwards-compat / safety: a few entries are sometimes written as command names instead of package names.
    # (e.g. "powerprofilesctl" is provided by "power-profiles-daemon" on Arch/CachyOS)
    if [[ "$platform" == "arch" ]]; then
        local normalized=()
        local p
        for p in "${pkgs[@]}"; do
            case "$p" in
                powerprofilesctl) normalized+=("power-profiles-daemon") ;;
                *) normalized+=("$p") ;;
            esac
        done
        pkgs=("${normalized[@]}")
    fi

    # Group-specific policy hooks for deterministic composition behavior.
    case "$group" in
        hyprland_base)
            local filtered_pkgs=()
            local package_name
            for package_name in "${pkgs[@]}"; do
                if [[ "$package_name" == "power-profiles-daemon" ]] && command -v tlp &>/dev/null; then
                    log_info "Skipping power-profiles-daemon (TLP is installed)"
                    continue
                fi
                filtered_pkgs+=("$package_name")
            done
            pkgs=("${filtered_pkgs[@]}")
            ;;
    esac

    if [[ ${#pkgs[@]} -eq 0 ]]; then
        log_info "No packages after policy filtering for ${platform}/${manager}/${group} (skipping)"
        return 0
    fi

    "$installer_fn" "${pkgs[@]}"
}

install_manifest_groups_by_prefix() {
    # Args: platform manager prefix installer_fn host feature_csv
    local platform="$1"
    local manager="$2"
    local prefix="$3"
    local installer_fn="$4"
    local host="${5:-}"
    local feature_csv="${6:-}"

    local groups=() values
    values=$(manifest_yq_query "$MANIFEST_FILE" ".platforms.${platform}.${manager} | keys | .[]" | sort) || return 1
    mapfile -t groups <<< "$values"

    local group
    for group in "${groups[@]}"; do
        [[ -z "$group" || "$group" == "null" ]] && continue
        [[ "$group" != "${prefix}"* ]] && continue
        install_manifest_group "$platform" "$manager" "$group" "$installer_fn" "$host" "$feature_csv" || return 1
    done
}

install_manager_group_batches() {
    # Args: platform manager host feature_csv
    local platform="$1"
    local manager="$2"
    local host="${3:-}"
    local feature_csv="${4:-}"

    local installer_fn="${PACKAGE_MANAGER_INSTALLER[$manager]:-}"
    if [[ -z "$installer_fn" ]]; then
        log_error "No package manager adapter configured for '$manager'"
        return 1
    fi

    local selector="${PACKAGE_MANAGER_SELECTOR[$manager]:-*}"
    if [[ -n "$BUNDLE_NAME" ]]; then
        selector="*"
    fi
    if [[ -z "$selector" || "$selector" == "*" ]]; then
        local groups=() values
        values=$(manifest_yq_query "$MANIFEST_FILE" ".platforms.${platform}.${manager} | keys | .[]" | sort) || return 1
        mapfile -t groups <<< "$values"

        local group
        for group in "${groups[@]}"; do
            [[ -z "$group" || "$group" == "null" ]] && continue
            install_manifest_group "$platform" "$manager" "$group" "$installer_fn" "$host" "$feature_csv" || return 1
        done
        return 0
    fi

    local selectors=()
    local IFS=','
    read -r -a selectors <<< "$selector"

    local selected_prefix
    for selected_prefix in "${selectors[@]}"; do
        [[ -z "$selected_prefix" ]] && continue
        install_manifest_groups_by_prefix "$platform" "$manager" "$selected_prefix" "$installer_fn" "$host" "$feature_csv" || return 1
    done
}

install_platform_manager_batches() {
    # Args: platform host feature_csv [manager...]
    # If manager list omitted, auto-discover manifest managers for platform and filter to configured adapters.
    local platform="$1"
    local host="${2:-}"
    local feature_csv="${3:-}"
    shift 3

    local manager_args=("$@")

    if [[ "${#manager_args[@]}" -eq 0 ]]; then
        local discovered_managers=() values
        values=$(manifest_yq_query "$MANIFEST_FILE" ".platforms.${platform} | keys | .[]" | sort) || return 1
        mapfile -t discovered_managers <<< "$values"
        manager_args=()
        local discovered_manager
        for discovered_manager in "${discovered_managers[@]}"; do
            [[ -z "$discovered_manager" || "$discovered_manager" == "null" ]] && continue
            if [[ -n "${PACKAGE_MANAGER_INSTALLER[$discovered_manager]:-}" ]]; then
                manager_args+=("$discovered_manager")
            fi
        done

        if [[ "${#manager_args[@]}" -eq 0 ]]; then
            log_warning "No package manager adapters configured for platform '$platform'"
            return 0
        fi
    fi

    local manager
    for manager in "${manager_args[@]}"; do
        install_manager_group_batches "$platform" "$manager" "$host" "$feature_csv" || return 1
    done
}

# Mirror the manager's no-bundle prefix policy and the shared bundle filter.
manager_selects_group() {
    local manager="$1" group="$2" host="$3"
    _bundle_allows_group "$group" "$host" || return 1
    [[ -n "$BUNDLE_NAME" ]] && return 0
    local selector="${PACKAGE_MANAGER_SELECTOR[$manager]:-*}" prefix
    [[ "$selector" == "*" || -z "$selector" ]] && return 0
    local prefixes=()
    local IFS=','
    read -r -a prefixes <<< "$selector"
    for prefix in "${prefixes[@]}"; do
        [[ -n "$prefix" && "$group" == "$prefix"* ]] && return 0
    done
    return 1
}

# Check every selected tier before repositories, packages, or bootstrap actions.
# Script providers use the same dispatch table as installation, not installed bytes.
preflight_selected_providers() {
    local platform="$1" host="$2" feature_csv="$3"
    local kind values manager group package field field_type element_type missing=0
    local managers=() groups=()
    kind=$(manifest_yq_query "$MANIFEST_FILE" ".platforms.${platform} | type") || return 1
    if [[ "$kind" != "!!map" ]]; then
        log_error "Manifest platform '${platform}' is missing or not a map"
        return 1
    fi
    values=$(manifest_yq_query "$MANIFEST_FILE" ".platforms.${platform} | keys | .[]") || return 1
    mapfile -t managers <<< "$values"
    for manager in "${managers[@]}"; do
        if [[ ! "$manager" =~ ^[A-Za-z0-9_]+$ ]]; then
            log_error "Invalid manifest manager '${manager}'"
            return 1
        fi
        kind=$(manifest_yq_query "$MANIFEST_FILE" ".platforms.${platform}.${manager} | type") || return 1
        [[ "$kind" == "!!map" ]] || { log_error "Manifest manager '${manager}' is not a map"; return 1; }
        values=$(manifest_yq_query "$MANIFEST_FILE" ".platforms.${platform}.${manager} | keys | .[]") || return 1
        groups=()
        [[ -z "$values" ]] || mapfile -t groups <<< "$values"
        for group in "${groups[@]}"; do
            if [[ ! "$group" =~ ^[A-Za-z0-9_]+$ ]]; then
                log_error "Invalid manifest group '${group}'"
                return 1
            fi
            manager_selects_group "$manager" "$group" "$host" || continue
            kind=$(manifest_yq_query "$MANIFEST_FILE" ".platforms.${platform}.${manager}.${group} | type") || return 1
            [[ "$kind" == "!!map" ]] || { log_error "Manifest group '${manager}/${group}' is not a map"; return 1; }
            for field in packages requires_hosts exclude_hosts requires_features; do
                field_type=$(manifest_yq_query "$MANIFEST_FILE" ".platforms.${platform}.${manager}.${group}.${field} | type") || return 1
                if [[ "$field_type" != "!!seq" && ( "$field" == "packages" || "$field_type" != "!!null" ) ]]; then
                    log_error "Manifest field '${manager}/${group}/${field}' must be a list"
                    return 1
                fi
                if [[ "$field_type" == "!!seq" ]]; then
                    values=$(manifest_yq_query "$MANIFEST_FILE" ".platforms.${platform}.${manager}.${group}.${field}[] | type") || return 1
                    while IFS= read -r element_type; do
                        [[ -z "$element_type" || "$element_type" == "!!str" ]] || {
                            log_error "Manifest field '${manager}/${group}/${field}' contains a non-string"
                            return 1
                        }
                    done <<< "$values"
                fi
            done
            values=$(manifest_group_packages "$MANIFEST_FILE" "$platform" "$manager" "$group" "$host" "$feature_csv") || return 1
            [[ -n "$values" ]] || continue
            case "${platform}:${manager}" in
                arch:pacman|arch:paru|arch:script|debian:apt|debian:script) ;;
                *)
                    log_error "No legacy adapter for selected ${platform}/${manager}/${group}: ${values//$'\n'/, }"
                    missing=1
                    continue
                    ;;
            esac
            [[ -n "${PACKAGE_MANAGER_INSTALLER[$manager]:-}" ]] && declare -F "${PACKAGE_MANAGER_INSTALLER[$manager]}" >/dev/null || {
                log_error "Missing legacy adapter for selected ${platform}/${manager}/${group}"
                missing=1
                continue
            }
            if [[ "$manager" == "script" ]]; then
                while IFS= read -r package; do
                    [[ -n "$package" ]] || continue
                    if ! script_package_provider "$package"; then
                        log_error "No legacy script provider for required ${platform}/${group}: ${package}"
                        missing=1
                    elif [[ "$package" == "passage" ]] && ! run_passage_provider preflight; then
                        log_error "Passage platform or ownership preflight failed"
                        missing=1
                    fi
                done <<< "$values"
            fi
        done
    done
    [[ "$missing" == 0 ]]
}

# Detect if system has -git versions of Hyprland packages installed
# Returns 0 if -git versions are found, 1 otherwise
has_hyprland_git_packages() {
    local git_packages=("hyprland-git" "hypridle-git" "hyprlock-git" "hyprutils-git" "hyprlang-git" "hyprcursor-git")
    
    for pkg in "${git_packages[@]}"; do
        if pacman -Qi "$pkg" &>/dev/null; then
            log_info "Detected -git package: $pkg"
            return 0
        fi
    done
    
    return 1
}

# --- Package Installation Helpers ---
install_pacman() {
    log_info "Installing with pacman: $*"
    local pkgs_to_install=()
    local pkgs_missing=()
    local pkg
    for pkg in "$@"; do
        # Skip empty entries defensively
        [[ -z "$pkg" ]] && continue

        # Skip if already installed
        if pacman -Qi "$pkg" &>/dev/null; then
            continue
        fi

        # If the package isn't found in sync DB, treat it as required-but-not-in-repos and
        # fall back to Chaotic-AUR/AUR via paru (still required; failure will abort).
        if ! pacman -Si "$pkg" &>/dev/null; then
            pkgs_missing+=("$pkg")
            continue
        fi

        pkgs_to_install+=("$pkg")
    done
    if [[ ${#pkgs_to_install[@]} -gt 0 ]]; then
        sudo pacman -S --noconfirm --needed "${pkgs_to_install[@]}"
    else
        log_info "All pacman packages already installed."
    fi

    # Required packages not in pacman repos:
    # 1) Ensure Chaotic-AUR is enabled and sync DB
    # 2) Retry pacman install (some packages exist only there)
    # 3) Fall back to paru (AUR build) and FAIL if still not installed
    if [[ ${#pkgs_missing[@]} -gt 0 ]]; then
        log_warning "Required packages not found in pacman repos; retrying via Chaotic-AUR then AUR: ${pkgs_missing[*]}"

        # Enable Chaotic-AUR if needed (no-op if already present), then refresh sync DB.
        add_chaotic_aur || true
        sudo pacman -Sy >/dev/null 2>&1 || true

        local now_available=()
        local still_missing=()
        for pkg in "${pkgs_missing[@]}"; do
            if pacman -Si "$pkg" &>/dev/null; then
                now_available+=("$pkg")
            else
                still_missing+=("$pkg")
            fi
        done

        if [[ ${#now_available[@]} -gt 0 ]]; then
            log_info "Installing from pacman repos after Chaotic-AUR refresh: ${now_available[*]}"
            sudo pacman -S --noconfirm --needed "${now_available[@]}"
        fi

        if [[ ${#still_missing[@]} -gt 0 ]]; then
            log_warning "Still missing from pacman repos; installing via paru (AUR build required): ${still_missing[*]}"
            install_paru "${still_missing[@]}"
        fi
    fi
}

install_paru() {
    command_exists paru || {
        log_info "AUR helper 'paru' not found, installing..."
        local tmp_dir
        tmp_dir=$(mktemp -d)
        sudo pacman -S --needed --noconfirm git base-devel
        git clone https://aur.archlinux.org/paru.git "$tmp_dir" && (cd "$tmp_dir" && makepkg -si --noconfirm)
        rm -rf "$tmp_dir"
        log_success "'paru' installed."
    }
    log_info "Installing with paru: $*"
    local pkgs_to_install=()
    for pkg in "$@"; do
        paru -Qi "$pkg" &>/dev/null || pkgs_to_install+=("$pkg")
    done
    if [[ ${#pkgs_to_install[@]} -gt 0 ]]; then
        # Non-interactive install:
        # - --skipreview avoids the "Proceed to review?" prompt
        # - --batchinstall avoids per-package prompts where possible
        #
        # For certain legacy GNOME stack packages (e.g. cogl/clutter), LTO can trigger GCC warnings
        # that become errors under some build configs. Disable LTO and relax that specific warning
        # to improve build stability.
        local build_env=()
        local mflags=(--nocheck)
        local joined=" ${pkgs_to_install[*]} "
        # If we're building anything that drags in the legacy GNOME stack (cogl/clutter),
        # apply defensive flags. Note: nemo-preview-git should match here too.
        if [[ "$joined" == *" cogl "* || "$joined" == *" clutter "* || "$joined" == *" nemo-preview"* ]]; then
            # makepkg sources /etc/makepkg.conf; pass our own config via `makepkg --config`
            # (through paru's --mflags) so the overrides reliably apply.
            local makepkg_conf
            makepkg_conf="$(mktemp /tmp/makepkg.conf.gnome-stack.XXXXXX)"
            cat >"$makepkg_conf" <<'EOF'
# Auto-generated by dotfiles installer for GNOME stack AUR builds (cogl/clutter).
#
# Goal: avoid brittle failures on new GCC toolchains where upstream code triggers
# maybe-uninitialized warnings that some build configs treat as errors, often under LTO.

. /etc/makepkg.conf

# Disable LTO (both via flags and makepkg option)
CFLAGS+=" -fno-lto -Wno-error=maybe-uninitialized -Wno-error -Wno-maybe-uninitialized"
CXXFLAGS+=" -fno-lto -Wno-error=maybe-uninitialized -Wno-error -Wno-maybe-uninitialized"
LDFLAGS+=" -fno-lto"
OPTIONS+=(!lto)
EOF

            build_env+=(
                env
                # Ensure we clean up even if paru aborts
                MAKEPKG_GNOME_STACK_CONF="$makepkg_conf"
            )

            # Use the custom config for this makepkg invocation
            mflags=(--config "$makepkg_conf" --nocheck)
        fi

        # For some GNOME stack AUR packages (notably gnome-bluetooth), the test suite can fail
        # on certain Python/gi/GIRepository combinations. Since these packages are required
        # for the desktop experience, we skip `check()` to avoid false negatives.
        "${build_env[@]}" paru -S --noconfirm --needed --removemake --sudoloop --skipreview --batchinstall --mflags "${mflags[*]}" "${pkgs_to_install[@]}"

        # Clean up temporary makepkg config if created
        if [[ -n "${makepkg_conf:-}" && -f "${makepkg_conf:-}" ]]; then
            rm -f "${makepkg_conf}" 2>/dev/null || true
        fi

        # Hard-required: verify they installed.
        local missing_after=()
        for pkg in "${pkgs_to_install[@]}"; do
            paru -Qi "$pkg" &>/dev/null || missing_after+=("$pkg")
        done
        if [[ ${#missing_after[@]} -gt 0 ]]; then
            log_error "Required AUR packages failed to install: ${missing_after[*]}"
            return 1
        fi
    else
        log_info "All AUR packages already installed."
    fi
}

add_chaotic_aur() {
    grep -q "chaotic-aur" /etc/pacman.conf || {
        log_info "Adding Chaotic-AUR repository..."
        sudo pacman-key --recv-key 3056513887B78AEB
        sudo pacman-key --lsign-key 3056513887B78AEB
        sudo pacman -U --noconfirm 'https://cdn-mirror.chaotic.cx/chaotic-aur/chaotic-keyring.pkg.tar.zst'
        sudo pacman -U --noconfirm 'https://cdn-mirror.chaotic.cx/chaotic-aur/chaotic-mirrorlist.pkg.tar.zst'
        echo -e "\n[chaotic-aur]\nInclude = /etc/pacman.d/chaotic-mirrorlist" | sudo tee -a /etc/pacman.conf
        sudo pacman -Sy
        log_success "Chaotic-AUR repository added."
    }
}

install_apt() {
    ensure_apt_repositories_updated
    log_info "Installing with apt: $*"
    local pkgs_to_install=()
    local pkgs_unavailable=()
    for pkg in "$@"; do
        if dpkg -l | grep -q "^ii  $pkg "; then
            continue
        fi
        if ! apt-cache show "$pkg" >/dev/null 2>&1; then
            pkgs_unavailable+=("$pkg")
            continue
        fi
        pkgs_to_install+=("$pkg")
    done
    if [[ ${#pkgs_unavailable[@]} -gt 0 ]]; then
        log_error "APT packages not found in configured repositories: ${pkgs_unavailable[*]}"
        return 1
    fi
    if [[ ${#pkgs_to_install[@]} -gt 0 ]]; then
        sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y "${pkgs_to_install[@]}"
    else
        log_info "All apt packages already installed."
    fi
}

download_to_file() {
    local url="$1"
    local output="$2"

    if command_exists curl; then
        curl -fsSL "$url" -o "$output"
        return $?
    fi

    if command_exists wget; then
        wget -qO "$output" "$url"
        return $?
    fi

    log_error "Neither curl nor wget is available for downloading: $url"
    return 1
}

github_latest_asset_url() {
    local repo="$1"
    local asset_regex="$2"

    if ! command_exists jq; then
        log_error "jq is required to resolve GitHub release assets"
        return 1
    fi

    curl -fsSL "https://api.github.com/repos/${repo}/releases/latest" \
        | jq -r --arg regex "$asset_regex" '.assets[]?.browser_download_url | select(test($regex))' \
        | head -n1
}

install_deb_from_url() {
    local label="$1"
    local url="$2"
    local deb_file
    deb_file="$(mktemp --suffix=.deb)"

    log_info "Downloading ${label} package from ${url}"
    if ! download_to_file "$url" "$deb_file"; then
        log_error "Failed to download ${label}"
        rm -f "$deb_file"
        return 1
    fi

    if ! sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y "$deb_file"; then
        log_error "Failed to install ${label}"
        rm -f "$deb_file"
        return 1
    fi

    rm -f "$deb_file"
    log_success "${label} installed successfully"
    return 0
}

install_deb_from_github_release() {
    local label="$1"
    local repo="$2"
    local asset_regex="$3"
    local url
    url="$(github_latest_asset_url "$repo" "$asset_regex")"

    if [[ -z "$url" ]]; then
        log_error "Failed to resolve latest release asset for ${label} from ${repo}"
        return 1
    fi

    install_deb_from_url "$label" "$url"
}

install_github_tarball_binary() {
    local label="$1"
    local repo="$2"
    local asset_regex="$3"
    local binary_name="$4"
    local install_name="${5:-$binary_name}"
    local url
    url="$(github_latest_asset_url "$repo" "$asset_regex")"

    if [[ -z "$url" ]]; then
        log_error "Failed to resolve latest release asset for ${label} from ${repo}"
        return 1
    fi

    local archive_file tmp_dir extracted_bin
    archive_file="$(mktemp)"
    tmp_dir="$(mktemp -d)"

    if ! download_to_file "$url" "$archive_file"; then
        log_error "Failed to download archive for ${label}"
        rm -f "$archive_file"
        rm -rf "$tmp_dir"
        return 1
    fi

    case "$url" in
        *.tar.gz|*.tgz)
            tar -xzf "$archive_file" -C "$tmp_dir"
            ;;
        *.tar.xz)
            tar -xJf "$archive_file" -C "$tmp_dir"
            ;;
        *.zip)
            unzip -q "$archive_file" -d "$tmp_dir"
            ;;
        *)
            log_error "Unsupported archive format for ${label}: $url"
            rm -f "$archive_file"
            rm -rf "$tmp_dir"
            return 1
            ;;
    esac

    extracted_bin="$(find "$tmp_dir" -type f -name "$binary_name" | head -n1)"
    if [[ -z "$extracted_bin" ]]; then
        log_error "Failed to locate ${binary_name} in extracted archive for ${label}"
        rm -f "$archive_file"
        rm -rf "$tmp_dir"
        return 1
    fi

    sudo install -m 0755 "$extracted_bin" "/usr/local/bin/${install_name}"

    rm -f "$archive_file"
    rm -rf "$tmp_dir"
    log_success "${label} installed successfully"
    return 0
}

install_gum_binary() {
    install_github_tarball_binary \
        "gum" \
        "charmbracelet/gum" \
        "gum_.*_Linux_x86_64\\.tar\\.gz$" \
        "gum"
}

install_lazygit_binary() {
    install_github_tarball_binary \
        "lazygit" \
        "jesseduffield/lazygit" \
        "lazygit_.*_linux_x86_64\\.tar\\.gz$" \
        "lazygit"
}

install_difftastic_binary() {
    install_github_tarball_binary \
        "difftastic" \
        "Wilfred/difftastic" \
        "difft-x86_64-unknown-linux-gnu\\.tar\\.gz$" \
        "difft"
}

install_github_cli_app() {
    if command_exists gh; then
        log_info "GitHub CLI is already installed."
        return 0
    fi

    local keyring="/etc/apt/keyrings/githubcli-archive-keyring.gpg"
    local repo_file="/etc/apt/sources.list.d/github-cli.list"
    local repo_url="https://cli.github.com/packages"
    local key_url="${repo_url}/githubcli-archive-keyring.gpg"
    local arch repo_line tmp_key
    arch="$(dpkg --print-architecture)"
    repo_line="deb [arch=${arch} signed-by=${keyring}] ${repo_url} stable main"
    tmp_key="$(mktemp)"

    if ! download_to_file "$key_url" "$tmp_key"; then
        log_error "Failed to download GitHub CLI apt keyring"
        rm -f "$tmp_key"
        return 1
    fi

    if ! sudo mkdir -p -m 755 /etc/apt/keyrings /etc/apt/sources.list.d; then
        log_error "Failed to prepare apt keyring/repository directories for GitHub CLI"
        rm -f "$tmp_key"
        return 1
    fi

    if ! sudo install -m 0644 "$tmp_key" "$keyring"; then
        log_error "Failed to install GitHub CLI apt keyring"
        rm -f "$tmp_key"
        return 1
    fi

    rm -f "$tmp_key"

    if ! sudo chmod go+r "$keyring"; then
        log_error "Failed to set GitHub CLI apt keyring permissions"
        return 1
    fi

    if ! printf '%s\n' "$repo_line" | sudo tee "$repo_file" >/dev/null; then
        log_error "Failed to configure GitHub CLI apt repository"
        return 1
    fi

    if ! sudo env DEBIAN_FRONTEND=noninteractive apt-get update; then
        log_error "Failed to refresh apt metadata after adding GitHub CLI repository"
        return 1
    fi

    if ! sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y gh; then
        log_error "Failed to install GitHub CLI from the official apt repository"
        return 1
    fi

    log_success "GitHub CLI installed successfully"
    return 0
}

install_mise_tool() {
    if command_exists mise || [[ -x "$HOME/.local/bin/mise" ]]; then
        log_info "mise is already installed."
        return 0
    fi

    if ! command_exists curl; then
        log_error "curl is required to install mise"
        return 1
    fi

    log_info "Installing mise..."
    if ! curl -fsSL https://mise.run | sh; then
        log_error "Failed to install mise"
        return 1
    fi

    log_success "mise installed successfully"
    return 0
}

install_joplin_app() {
    if [[ -x "$HOME/.joplin/Joplin.AppImage" ]]; then
        log_info "Joplin is already installed."
        return 0
    fi

    if ! command_exists wget && ! command_exists curl; then
        log_error "wget or curl is required to install Joplin"
        return 1
    fi

    log_info "Installing Joplin via upstream installer..."
    if command_exists wget; then
        if ! wget -qO- https://raw.githubusercontent.com/laurent22/joplin/dev/Joplin_install_and_update.sh | bash -s -- --silent; then
            log_error "Failed to install Joplin"
            return 1
        fi
    else
        if ! curl -fsSL https://raw.githubusercontent.com/laurent22/joplin/dev/Joplin_install_and_update.sh | bash -s -- --silent; then
            log_error "Failed to install Joplin"
            return 1
        fi
    fi

    log_success "Joplin installed successfully"
    return 0
}

install_vivaldi_app() {
    install_deb_from_url \
        "Vivaldi" \
        "https://downloads.vivaldi.com/stable/vivaldi-stable_amd64.deb"
}

install_vscode_app() {
    local channel="$1"
    local label
    local url

    case "$channel" in
        stable)
            label="Visual Studio Code"
            url="https://update.code.visualstudio.com/latest/linux-deb-x64/stable"
            ;;
        insiders)
            label="Visual Studio Code Insiders"
            url="https://update.code.visualstudio.com/latest/linux-deb-x64/insider"
            ;;
        *)
            log_error "Unknown VS Code channel: $channel"
            return 1
            ;;
    esac

    install_deb_from_url "$label" "$url"
}

install_localsend_app() {
    install_deb_from_github_release \
        "LocalSend" \
        "localsend/localsend" \
        ".*linux-x86-64\\.deb$"
}

resolve_reaper_download_url() {
    local arch_suffix
    case "$(uname -m)" in
        x86_64)
            arch_suffix="linux_x86_64"
            ;;
        aarch64|arm64)
            arch_suffix="linux_aarch64"
            ;;
        *)
            log_error "Unsupported architecture for REAPER: $(uname -m)"
            return 1
            ;;
    esac

    local downloads_page page_file
    downloads_page="https://www.reaper.fm/download.php"
    page_file="$(mktemp)"
    if ! download_to_file "$downloads_page" "$page_file"; then
        log_error "Failed to fetch REAPER download page"
        rm -f "$page_file"
        return 1
    fi

    local url
    url="$(grep -oE "https?://[^\"'[:space:]]*reaper[0-9]+_${arch_suffix}\\.tar\\.xz" "$page_file" | head -n1)"
    rm -f "$page_file"

    if [[ -z "$url" ]]; then
        log_error "Failed to resolve REAPER tarball URL from vendor download page"
        return 1
    fi

    printf '%s\n' "$url"
}

install_reaper_app() {
    if command_exists reaper || [[ -x "/opt/REAPER/reaper" ]]; then
        log_info "REAPER is already installed."
        return 0
    fi

    local url
    if ! url="$(resolve_reaper_download_url)"; then
        return 1
    fi

    local archive_file tmp_dir installer
    archive_file="$(mktemp)"
    tmp_dir="$(mktemp -d)"

    if ! download_to_file "$url" "$archive_file"; then
        log_error "Failed to download REAPER tarball"
        rm -f "$archive_file"
        rm -rf "$tmp_dir"
        return 1
    fi

    if ! tar -xJf "$archive_file" -C "$tmp_dir"; then
        log_error "Failed to extract REAPER tarball"
        rm -f "$archive_file"
        rm -rf "$tmp_dir"
        return 1
    fi

    installer="$(find "$tmp_dir" -type f -name "install-reaper.sh" | head -n1)"
    if [[ -z "$installer" ]]; then
        log_error "REAPER installer script not found in vendor tarball"
        rm -f "$archive_file"
        rm -rf "$tmp_dir"
        return 1
    fi

    log_info "Installing REAPER from official vendor tarball..."
    if ! printf 'Y\nY\nY\n1\nI\n' | sudo bash "$installer"; then
        log_error "Official REAPER installer failed"
        rm -f "$archive_file"
        rm -rf "$tmp_dir"
        return 1
    fi

    rm -f "$archive_file"
    rm -rf "$tmp_dir"
    log_success "REAPER installed successfully"
}

run_passage_provider() {
    local action="$1" arch
    arch="$(uname -m)" || return 1
    local provider="$REPO_ROOT/infra/ansible/roles/packages/files/passage-provider.py"
    if [[ "$(id -u)" == 0 ]]; then
        /usr/bin/python3 "$provider" "$action" "$arch"
    else
        sudo /usr/bin/python3 "$provider" "$action" "$arch"
    fi
}

install_passage() {
    run_passage_provider install
}

script_package_installed() {
    local package_name="$1"

    case "$package_name" in
        gum) command_exists gum ;;
        gh) command_exists gh ;;
        lazygit) command_exists lazygit ;;
        difftastic) command_exists difft ;;
        mise) command_exists mise || [[ -x "$HOME/.local/bin/mise" ]] ;;
        joplin-desktop) [[ -x "$HOME/.joplin/Joplin.AppImage" ]] ;;
        localsend) command_exists localsend || command_exists localsend_app ;;
        vivaldi) command_exists vivaldi || dpkg -s vivaldi-stable >/dev/null 2>&1 ;;
        visual-studio-code-bin) command_exists code ;;
        visual-studio-code-insiders-bin) command_exists code-insiders ;;
        reaper) command_exists reaper || [[ -x "/opt/REAPER/reaper" ]] ;;
        *)
            return 1
            ;;
    esac
}

script_package_provider() {
    SCRIPT_PROVIDER=()
    case "$1" in
        passage) SCRIPT_PROVIDER=(install_passage) ;;
        gum) SCRIPT_PROVIDER=(install_gum_binary) ;;
        gh) SCRIPT_PROVIDER=(install_github_cli_app) ;;
        lazygit) SCRIPT_PROVIDER=(install_lazygit_binary) ;;
        difftastic) SCRIPT_PROVIDER=(install_difftastic_binary) ;;
        mise) SCRIPT_PROVIDER=(install_mise_tool) ;;
        joplin-desktop) SCRIPT_PROVIDER=(install_joplin_app) ;;
        localsend) SCRIPT_PROVIDER=(install_localsend_app) ;;
        vivaldi) SCRIPT_PROVIDER=(install_vivaldi_app) ;;
        visual-studio-code-bin) SCRIPT_PROVIDER=(install_vscode_app stable) ;;
        visual-studio-code-insiders-bin) SCRIPT_PROVIDER=(install_vscode_app insiders) ;;
        reaper) SCRIPT_PROVIDER=(install_reaper_app) ;;
        *) return 1 ;;
    esac
    declare -F "${SCRIPT_PROVIDER[0]}" >/dev/null
}

install_script() {
    log_info "Installing with script adapter: $*"

    local failed_packages=()
    local package_name
    for package_name in "$@"; do
        [[ -z "$package_name" ]] && continue

        if ! script_package_provider "$package_name"; then
            log_error "No script installer is defined for package '${package_name}'"
            failed_packages+=("$package_name")
            continue
        fi
        if script_package_installed "$package_name"; then
            log_info "${package_name} is already installed."
            continue
        fi

        if ! "${SCRIPT_PROVIDER[@]}"; then
            failed_packages+=("$package_name")
        fi
    done

    if [[ ${#failed_packages[@]} -gt 0 ]]; then
        log_error "Script-installed packages failed: ${failed_packages[*]}"
        return 1
    fi
}

# --- Application-Specific Installers ---
install_cursor_app() {
    log_info "Installing Cursor..."
    command_exists cursor && {
        log_info "Cursor is already installed."
        return 0
    }
    
    log_info "Installing Cursor..."
    local tmp_dir
    tmp_dir=$(mktemp -d)
    git clone https://github.com/ZanzyTHEBar/cursor-linux-installer.git "$tmp_dir"
    (cd "$tmp_dir" && ./install.sh)
    rm -rf "$tmp_dir"
    log_success "Cursor installed successfully."
    return 0
}

# --- OS-Specific Installation Functions ---
install_for_arch() {
    local host="$1"
    local feature_csv="$2"
    local platform_key="arch"

    log_info "Updating pacman repositories..."
    sudo pacman -Sy || return 1

    # Run package manager adapters with platform policy for non-bundle installs.
    install_platform_manager_batches "$platform_key" "$host" "$feature_csv" || return 1
    
    # Automatically detect if this host needs Hyprland packages
    if is_hyprland_host "$HOSTS_DIR" "$host"; then
        log_info "Installing Hyprland specific packages for host: $host"
        add_chaotic_aur

        local skip_hyprland_installs="false"
        
        # Check for -git packages and replace with stable versions
        if has_hyprland_git_packages; then
            if [[ "$KEEP_GIT_HYPRLAND" == "true" ]]; then
                log_warning "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                log_warning "Detected -git versions of Hyprland packages!"
                log_warning "Keeping -git versions as requested (--keep-git-hyprland flag)"
                log_warning ""
                log_warning "Installed -git packages:"
                for pkg in "hyprland-git" "hypridle-git" "hyprlock-git" "hyprutils-git" "hyprlang-git" "hyprcursor-git"; do
                    if is_package_installed "$pkg"; then
                        log_warning "  ✓ $pkg"
                    fi
                done
                log_warning ""
                log_warning "Note: -git versions may be unstable. To switch to stable:"
                log_warning "  Run install script without --keep-git-hyprland flag"
                log_warning "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                # Skip stable package installation, but continue with the rest of this script
                skip_hyprland_installs="true"
            else
                log_warning "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                log_warning "Detected -git versions of Hyprland packages!"
                log_warning "Replacing with stable versions for better compatibility..."
                log_warning ""
                
                # List detected -git packages
                local git_pkgs_found=()
                for pkg in "hyprland-git" "hypridle-git" "hyprlock-git" "hyprutils-git" "hyprlang-git" "hyprcursor-git"; do
                    if is_package_installed "$pkg"; then
                        git_pkgs_found+=("$pkg")
                        log_warning "  ✓ Found: $pkg"
                    fi
                done
                
                log_warning ""
                log_info "Removing -git packages: ${git_pkgs_found[*]}"
                
                # Remove all -git packages at once to avoid dependency issues
                if [[ ${#git_pkgs_found[@]} -gt 0 ]]; then
                    sudo pacman -Rdd --noconfirm "${git_pkgs_found[@]}" 2>/dev/null || {
                        log_error "Failed to remove -git packages, trying with paru..."
                        paru -Rdd --noconfirm "${git_pkgs_found[@]}" 2>/dev/null || {
                            log_error "Failed to remove -git packages. Manual intervention required."
                            log_error "Run: sudo pacman -Rdd ${git_pkgs_found[*]}"
                            exit 1
                        }
                    }
                    log_success "Removed -git packages successfully"
                fi
                
                log_warning "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            fi
        fi

        if [[ "$skip_hyprland_installs" != "true" ]]; then
            if command_exists paru && paru -Qi walker-bin &>/dev/null; then
                log_info "Removing legacy walker-bin package in favour of walker"
                paru -Rns --noconfirm walker-bin || true
            fi

            # Install Elephant (meta package bundles providers)
            log_info "Installing Elephant stack..."
            legacy_elephant_bin_pkgs=(
                "elephant-bin"
                "elephant-desktopapplications-bin"
                "elephant-files-bin"
                "elephant-runner-bin"
                "elephant-clipboard-bin"
                "elephant-providerlist-bin"
                "elephant-menus-bin"
                "elephant-calc-bin"
                "elephant-todo-bin"
                "elephant-bluetooth-bin"
                "elephant-websearch-bin"
                "elephant-archlinuxpkgs-bin"
                "elephant-bookmarks-bin"
                "elephant-symbols-bin"
                "elephant-unicode-bin"
            )
            local to_remove=()
            local legacy_pkg
            for legacy_pkg in "${legacy_elephant_bin_pkgs[@]}"; do
                if command_exists paru && paru -Qi "$legacy_pkg" &>/dev/null; then
                    to_remove+=("$legacy_pkg")
                fi
            done
            if [[ ${#to_remove[@]} -gt 0 ]]; then
                log_info "Removing legacy Elephant bin packages: ${to_remove[*]}"
                paru -Rns --noconfirm "${to_remove[@]}" || true
            fi

        else
            log_warning "Skipping Hyprland stable installs due to --keep-git-hyprland"
        fi
    else
        log_info "Host '$host' is not configured for Hyprland, skipping Hyprland packages"
    fi
    
    # Cursor installation policy:
    # - --no-cursor        => skip
    # - --cursor           => force install
    # - default (auto)     => install on Hyprland hosts only
    local should_install_cursor="false"
    if [[ "$SKIP_CURSOR_INSTALL" == "true" ]]; then
        should_install_cursor="false"
        elif [[ "$FORCE_CURSOR_INSTALL" == "true" ]]; then
        should_install_cursor="true"
        elif is_hyprland_host "$HOSTS_DIR" "$host"; then
        should_install_cursor="true"
    fi
    if [[ "$should_install_cursor" == "true" ]]; then
        install_cursor_app || log_warning "Cursor installation failed (continuing)"
    else
        log_info "Skipping Cursor installation"
    fi
    
    return 0
}

install_for_debian() {
    local host="${1:-}"
    local feature_csv="$2"
    local platform_key="debian"
    local platform_id
    platform_id="$(detect_platform)"
    local provider_track
    provider_track="$(platform_provider_track "$platform_id")"

    log_info "Debian-family support track: ${provider_track}"
    log_info "Platform context: $(platform_summary "$platform_id")"

    if [[ -n "$host" ]] && is_hyprland_host "$HOSTS_DIR" "$host" && ! platform_track_supports_hyprland_archive "$provider_track"; then
        log_warning "Hyprland host '${host}' is on deferred track '${provider_track}'; installer will keep base desktop parity and leave unsupported core components explicit"
    fi

    # Resolve and verify against existing APT metadata without refreshing it.
    pkgsolve_resolve_and_verify_debian_plan "$host" "$feature_csv" || return 1

    # Script-backed Debian groups still use the existing shell adapter flow.
    install_platform_manager_batches "$platform_key" "$host" "$feature_csv" "script" || return 1

    local should_install_cursor="false"
    if [[ "$SKIP_CURSOR_INSTALL" == "true" ]]; then
        should_install_cursor="false"
    elif [[ "$FORCE_CURSOR_INSTALL" == "true" ]]; then
        should_install_cursor="true"
    elif is_hyprland_host "$HOSTS_DIR" "$host"; then
        should_install_cursor="true"
    fi

    if [[ "$should_install_cursor" == "true" ]]; then
        install_cursor_app || log_warning "Cursor installation failed (continuing)"
    else
        log_info "Skipping Cursor installation"
    fi
}

# --- Post-Install Setup ---
finalize_setup() {
    local platform
    platform=$(detect_platform)
    local current_user
    current_user="${USER:-$(id -un)}"
    log_info "Finalizing setup..."
    
    # Refresh font cache on Linux
    if command_exists fc-cache; then
        log_info "Updating font cache..."
        fc-cache -fv
    fi
    
    # Change default shell to zsh
    if [[ "$SHELL" != */zsh ]] && command_exists zsh; then
        local zsh_path
        zsh_path="$(command -v zsh)"
        log_info "Changing default shell to zsh..."
        if sudo chsh -s "$zsh_path" "$current_user"; then
            log_success "Default shell changed to zsh. Please log out and back in."
        else
            log_warning "Failed to change default shell."
        fi
    fi
    
}

# --- Main Function ---
main() {
    local platform
    platform=$(detect_platform)
    local host=""
    
    # Parse arguments
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --host)
                if [[ $# -gt 1 && -n "${2:-}" && ! "${2:-}" =~ ^-- ]]; then
                    host="$2"
                    shift 2
                else
                    log_error "Missing host argument for --host"
                    log_info "Available host configurations: $(get_available_hosts "$HOSTS_DIR" | tr '\n' ' ')"
                    log_info "Usage: $0 --host <host>"
                    exit 1
                fi
            ;;
            --cursor)
                FORCE_CURSOR_INSTALL=true
                shift
            ;;
            --no-cursor)
                SKIP_CURSOR_INSTALL=true
                shift
            ;;
            --keep-git-hyprland)
                KEEP_GIT_HYPRLAND=true
                shift
            ;;
            --bundle)
                if [[ $# -gt 1 && -n "${2:-}" && ! "${2:-}" =~ ^-- ]]; then
                    BUNDLE_NAME="$2"
                    shift 2
                else
                    log_error "Missing bundle name for --bundle"
                    log_info "Available bundles (from manifest):"
                    manifest_validate && \
                        manifest_list_bundles "$MANIFEST_FILE" | while read -r b; do echo "  $b"; done
                    exit 1
                fi
            ;;
            --best-effort)
                PKGSOLVE_MODE="best-effort"
                shift
            ;;
            --vendor-creative)
                ENABLE_VENDOR_CREATIVE=true
                shift
            ;;
            *)
                log_error "Unknown argument: $1"
                log_info "Usage: $0 [--host <host>] [--cursor|--no-cursor] [--keep-git-hyprland] [--bundle NAME] [--best-effort] [--vendor-creative]"
                exit 1
            ;;
        esac
    done

    # Default to detected hostname if not specified
    if [[ -z "$host" ]]; then
        host=$(detect_host "$HOSTS_DIR")
    fi

    # Temporary retirement blocker: the legacy bundle/pkgsolve path cannot
    # represent inventory-derived hardware groups. Do not silently omit them.
    if [[ -n "$host" ]]; then
        if [[ ! "$host" =~ ^[A-Za-z0-9][A-Za-z0-9_.-]*$ ]]; then
            log_error "Invalid host name"
            return 1
        fi
        if [[ -e "$REPO_ROOT/infra/ansible/inventory/host_vars/$host" || -e "$REPO_ROOT/infra/ansible/inventory/host_vars/$host.yml" ]]; then
            log_error "Legacy package selection for managed host '$host' is temporarily blocked: it cannot represent inventory capabilities. Use the inventory-driven packages role; legacy retirement is incomplete."
            return 1
        fi
    fi

    local platform_key
    platform_key=$(canonical_platform_key "$platform") || return 1
    case "$platform_key" in
        arch|debian) ;;
        *) log_error "Unsupported platform: $platform"; return 1 ;;
    esac

    manifest_validate || return 1

    # Validate bundle if specified
    if [[ -n "$BUNDLE_NAME" ]]; then
        if [[ ! "$BUNDLE_NAME" =~ ^[A-Za-z0-9_]+$ ]]; then
            log_error "Invalid bundle name: $BUNDLE_NAME"
            return 1
        fi
        local bundle_exists
        bundle_exists=$(manifest_yq_query "$MANIFEST_FILE" ".bundles.${BUNDLE_NAME} | type") || return 1
        if [[ "$bundle_exists" != "!!map" ]]; then
            log_error "Unknown bundle: $BUNDLE_NAME"
            log_info "Available bundles:"
            manifest_list_bundles "$MANIFEST_FILE" | while read -r b; do echo "  $b"; done
            exit 1
        fi
        log_info "Bundle mode: installing groups from bundle '$BUNDLE_NAME'"
    fi
    load_bundle_group_set "$BUNDLE_NAME" || return 1

    local feature_csv
    feature_csv=$(feature_csv_for_host "$host") || return 1
    preflight_selected_providers "$platform_key" "$host" "$feature_csv" || {
        log_error "Selected package plan has missing providers or invalid manifest data; no package actions started"
        return 1
    }
    if [[ "$platform_key" == "debian" ]] && ! resolve_pkgsolve_bin >/dev/null; then
        log_error "pkgsolve binary not found; build it separately or set PKGSOLVE_BIN before package actions"
        return 1
    fi

    log_info "Starting package installation on $platform (Host: ${host:-generic})..."
    log_info "Platform summary: $(platform_summary "$platform")"
    if [[ "$ENABLE_VENDOR_CREATIVE" == "true" ]]; then
        log_info "Vendor creative installers are enabled for this run"
    fi
    
    case "$platform_key" in
        "arch")
            install_for_arch "$host" "$feature_csv" || {
                log_error "Failed to install packages for Arch platform"
                exit 1
            }
            ;;
        "debian")
            install_for_debian "$host" "$feature_csv" || {
                log_error "Failed to install packages for Debian platform"
                exit 1
            }
            ;;
        *)
            log_error "Unsupported platform: $platform"
            exit 1
            ;;
    esac
    
    log_info "Finalizing setup..."
    finalize_setup || log_warning "Finalization had issues (continuing)"
    
    log_success "Package and font installation completed!"
}

# Run main function
main "$@"
