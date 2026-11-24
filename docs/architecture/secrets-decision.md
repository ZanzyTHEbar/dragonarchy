# Secrets ownership

Passage is the password manager selected by every managed host. The package
role installs the pinned [upstream Passage](https://github.com/FiloSottile/passage)
shell program and the pinned official Rage backend. A minimal source change
binds the script directly to its private Rage executable for interactive and
noninteractive use. Rage implements the age encryption format; a standalone
age command is not selected. Native qualification remains deferred.

Personal identities, password stores, and existing encrypted files are outside
managed provisioning. No import, conversion, deletion, or automatic secret
operation is authorized. Do not commit plaintext credentials.
