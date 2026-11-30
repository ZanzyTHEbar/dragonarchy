# AMD GPU CoreCtrl policy

Firedragon explicitly selects `amd_gpu_tools` and
`amd_gpu_corectrl_policy: true`. The tools capability resolves the native
`hardware_amd_gpu_tools` group, including CoreCtrl. Ordinary AMD graphics
selection without that capability does not select or require this policy. A
host can select the tools without opting into passwordless authorization.

The selected host payload installs `/etc/polkit-1/rules.d/90-corectrl.rules`.
Like the retained firedragon setup rule, it grants passwordless authorization
only for `org.corectrl.helper.init` and `org.corectrl.helperkiller.init`, and
only to a local, active subject in `wheel`. It does not authorize other actions.
Other polkit rules and vendor policy may also affect the effective decision.

Before base/package actions, and again when the AMD role runs, the role
inspects the source and destination. When needed, the CoreCtrl publisher creates
only missing `/etc/polkit-1` and `/etc/polkit-1/rules.d` directories as root:root
0755. It refuses unsafe existing parents and does not change their metadata.
This permits the role's selected route to publish even if the base role has not
created those directories; the base role has its own directory policy. A fresh
destination is published using an exclusive hard link from a root-owned private anchor under
`/etc/.dragonarchy-corectrl-policy`. A subsequent run accepts the target only
when it is the same inode as that protected anchor, with the declared bytes and
expected metadata. Matching bytes alone do not establish ownership. An existing
unowned file or symlink, including a Stow link, is refused and left intact;
there is no legacy adoption or removal. The existing generic AMD polkit writer
cannot write the CoreCtrl destination.

The read-only inspector runs in Ansible check mode and reports a potential
change for a fresh destination; it does not create directories, the owner or
rule. Other roles and Ansible transport retain their own check-mode behavior.
Failed or interrupted publication can leave newly created directories or an
incomplete private owner; the latter is refused on subsequent runs. Neither
is automatically cleaned up. Source or owned-file drift,
missing/changed target or unsafe parents also require explicit investigation,
not automatic repair. Removing the capability does not remove a previously
published rule.

This narrow design assumes trusted root, serialized cooperating privileged
writers, stable paths/mounts and hard-link and directory-fsync support within
`/etc`. It does not protect against hostile root or concurrent mount/parent
replacement. Native polkit/CoreCtrl behavior, repeat convergence, and any
legacy cutover/recovery require separate authorization and qualification.
