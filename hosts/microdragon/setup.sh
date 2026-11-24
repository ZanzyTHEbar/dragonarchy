#!/bin/bash
# Microdragon Host-Specific Setup
#
# DEPRECATED: This entry point refuses legacy setup.
#
# System configuration for this host is now owned by Ansible roles:
#   - common, base, packages, users, netbird
#
# User configuration is owned by chezmoi manifests.
#
# For the canonical state, see infra/ansible/ and infra/chezmoi/manifests/.
#

set -e

cat <<'EOF' >&2
WARNING: This script is deprecated and should not be run.

All system configuration for this host is now managed by Ansible.
Run ./install --host microdragon instead.
EOF
exit 1
