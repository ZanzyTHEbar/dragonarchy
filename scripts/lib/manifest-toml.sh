#!/usr/bin/env bash

# Use only the caller-supplied PATH; parser provisioning belongs to the controller.
manifest_yq_resolve_bin() {
    local found version
    if ! found=$(command -v yq) || [[ ! -x "$found" ]] \
        || ! version=$("$found" --version 2>/dev/null) \
        || [[ "$version" != *"mikefarah"* || ! "$version" =~ version[[:space:]]v4\. ]]; then
        printf '%s\n' "mikefarah yq v4 is required on PATH; install it on the controller before continuing" >&2
        return 1
    fi
    printf '%s\n' "$found"
}
