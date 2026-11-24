#!/usr/bin/env bash

# TOML manifest helpers (requires yq v4).
#
# Expected:
#   yq -p=toml -r '.path.to.value' file.toml

__manifest_log_error() {
    printf '%s\n' "$*" >&2
}

manifest_yq_query() {
    local manifest_file="$1"
    local query="$2"

    local yq_bin
    yq_bin=$(manifest_yq_resolve_bin) || return 1

    "$yq_bin" -p=toml -r "$query" "$manifest_file"
}

__manifest_yq_is_v4() {
    local yq_bin="$1"
    [[ -z "$yq_bin" ]] && return 1
    [[ ! -x "$yq_bin" ]] && return 1

    local version
    version=$("$yq_bin" --version 2>/dev/null) || return 1
    [[ "$version" == *"mikefarah"* && "$version" =~ version[[:space:]]v4\. ]]
}

# Use only the caller-supplied PATH; parser provisioning belongs to the controller.
manifest_yq_resolve_bin() {
    local found
    if ! found=$(command -v yq) || ! __manifest_yq_is_v4 "$found"; then
        __manifest_log_error "mikefarah yq v4 is required on PATH; install it on the controller before continuing"
        return 1
    fi
    printf '%s\n' "$found"
}

# Check if a group is enabled for a given host + feature set.
# Args: manifest_file platform manager group host feature_csv
# Returns 1 for disabled/missing groups, 2 for parser errors.
manifest_group_enabled() {
    local manifest_file="$1"
    local platform="$2"
    local manager="$3"
    local group="$4"
    local host="${5:-}"
    local feature_csv="${6:-}"

    local base_path=".platforms.${platform}.${manager}.${group}"

    # If group missing entirely, treat as disabled.
    local exists
    exists=$(manifest_yq_query "$manifest_file" "${base_path} | type") || return 2
    [[ -z "$exists" || "$exists" == "null" || "$exists" == "!!null" ]] && return 1

    local required_features required_hosts excluded_hosts
    required_features=$(manifest_yq_query "$manifest_file" "${base_path}.requires_features[]") || return 2
    required_hosts=$(manifest_yq_query "$manifest_file" "${base_path}.requires_hosts[]") || return 2
    excluded_hosts=$(manifest_yq_query "$manifest_file" "${base_path}.exclude_hosts[]") || return 2

    # requires_features
    local required_feature
    while IFS= read -r required_feature; do
        [[ -z "$required_feature" || "$required_feature" == "null" ]] && continue
        if [[ ",${feature_csv}," != *",${required_feature},"* ]]; then
            return 1
        fi
    done <<< "$required_features"

    # requires_hosts
    local has_requires_hosts="false"
    local required_host
    while IFS= read -r required_host; do
        [[ -z "$required_host" || "$required_host" == "null" ]] && continue
        has_requires_hosts="true"
        [[ -n "$host" && "$host" == "$required_host" ]] && {
            has_requires_hosts="matched"
            break
        }
    done <<< "$required_hosts"

    if [[ "$has_requires_hosts" == "true" ]]; then
        return 1
    fi

    # exclude_hosts
    local excluded_host
    while IFS= read -r excluded_host; do
        [[ -z "$excluded_host" || "$excluded_host" == "null" ]] && continue
        [[ -n "$host" && "$host" == "$excluded_host" ]] && return 1
    done <<< "$excluded_hosts"

    return 0
}

# Emit packages for a group, one per line.
# Args: manifest_file platform manager group host feature_csv
manifest_group_packages() {
    local manifest_file="$1"
    local platform="$2"
    local manager="$3"
    local group="$4"
    local host="${5:-}"
    local feature_csv="${6:-}"

    local status=0
    manifest_group_enabled "$manifest_file" "$platform" "$manager" "$group" "$host" "$feature_csv" || status=$?
    if [[ "$status" == 1 ]]; then
        return 0
    elif [[ "$status" != 0 ]]; then
        return "$status"
    fi

    manifest_yq_query "$manifest_file" ".platforms.${platform}.${manager}.${group}.packages[]"
}

# ─── Bundle helpers ─────────────────────────────────────────────

# List all bundle names defined in [bundles.*], one per line.
# Args: manifest_file
manifest_list_bundles() {
    local manifest_file="$1"
    manifest_yq_query "$manifest_file" '.bundles | keys | .[]'
}

# Resolve a bundle name to its constituent group names, one per line.
# Args: manifest_file bundle_name
manifest_bundle_groups() {
    local manifest_file="$1"
    local bundle_name="$2"
    # Use associative arrays for dedupe and cycle avoidance.
    local -A bundle_seen=()
    local -A group_seen=()
    local -a group_output=()

    __manifest_bundle_groups_resolve() {
        local node="$1"
        [[ -z "$node" ]] && return 0
        if [[ ! "$node" =~ ^[A-Za-z0-9_]+$ ]]; then
            __manifest_log_error "Invalid bundle name: $node"
            return 1
        fi
        if [[ -n "${bundle_seen[$node]:-}" ]]; then
            return 0
        fi
        bundle_seen["$node"]=1

        local exists
        exists=$(manifest_yq_query "$manifest_file" ".bundles.${node} | type") || return 1
        if [[ "$exists" != "!!map" ]]; then
            __manifest_log_error "Bundle not found or not a map: $node"
            return 1
        fi

        local field field_type element_type
        for field in extends groups; do
            field_type=$(manifest_yq_query "$manifest_file" ".bundles.${node}.${field} | type") || return 1
            if [[ "$field_type" != "!!seq" && "$field_type" != "!!null" ]]; then
                __manifest_log_error "Bundle ${node}.${field} must be a list"
                return 1
            fi
            if [[ "$field_type" == "!!seq" ]]; then
                local types
                types=$(manifest_yq_query "$manifest_file" ".bundles.${node}.${field}[] | type") || return 1
                while IFS= read -r element_type; do
                    [[ -z "$element_type" || "$element_type" == "!!str" ]] || {
                        __manifest_log_error "Bundle ${node}.${field} contains a non-string"
                        return 1
                    }
                done <<< "$types"
            fi
        done

        local extended=() values
        values=$(manifest_yq_query "$manifest_file" ".bundles.${node}.extends[]") || return 1
        mapfile -t extended <<< "$values"

        local ext
        for ext in "${extended[@]}"; do
            [[ -z "$ext" || "$ext" == "null" ]] && continue
            __manifest_bundle_groups_resolve "$ext" || return 1
        done

        local groups=()
        values=$(manifest_yq_query "$manifest_file" ".bundles.${node}.groups[]") || return 1
        mapfile -t groups <<< "$values"

        local g
        for g in "${groups[@]}"; do
            [[ -z "$g" || "$g" == "null" ]] && continue
            if [[ ! "$g" =~ ^[A-Za-z0-9_]+$ ]]; then
                __manifest_log_error "Invalid bundle group: $g"
                return 1
            fi
            if [[ -z "${group_seen[$g]:-}" ]]; then
                group_seen["$g"]=1
                group_output+=("$g")
            fi
        done
    }

    __manifest_bundle_groups_resolve "$bundle_name" || return 1
    printf '%s\n' "${group_output[@]}"
}
