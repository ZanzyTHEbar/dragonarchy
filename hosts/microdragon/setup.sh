#!/bin/bash
# shellcheck disable=SC1091,SC2317
#
# Microdragon Host-Specific Setup
#
# Host-specific setup reference for the Raspberry Pi.
#
# ⚠️  DEPRECATED: This script is reference-only. Do not execute.
#
# System configuration for this host is now owned by Ansible roles:
#   - common, base, packages, users
#
# User configuration is owned by chezmoi manifests.
#
# This file is retained as documentation of the legacy setup.
# For the canonical state, see infra/ansible/ and infra/chezmoi/manifests/.
#

set -e

cat <<'EOF' >&2
WARNING: This script is deprecated and should not be run.

All system configuration for this host is now managed by Ansible.
Run ./install --host microdragon instead.
EOF
exit 1

# Get script directory and source logging utilities
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck disable=SC1091  # Runtime-resolved path to logging library
source "${SCRIPT_DIR}/../../scripts/lib/logging.sh"
source "${SCRIPT_DIR}/../../scripts/lib/install-state.sh"

log_info "Running setup for microdragon (Raspberry Pi)..."

# Handle --reset flag to force re-run all steps
if [[ "${1:-}" == "--reset" ]]; then
    reset_all_steps
    log_info "Installation state reset. All steps will be re-run."
    echo
fi

log_success "Microdragon setup complete!"
