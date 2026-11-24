use std::path::PathBuf;

use pkgsolve::manifest;

#[test]
fn resolves_legacy_headless_and_default_goals_from_repo_manifest() {
    let manifest_path =
        PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../scripts/install/deps.manifest.toml");

    for bundle in [Some("minimal"), None] {
        let goals = manifest::resolve_manifest_goals(
            &manifest_path,
            "debian",
            "apt",
            bundle,
            Some("headless"),
            &[],
        )
        .expect("manifest goals should resolve");

        assert!(goals.iter().any(|goal| goal.package == "vim"));
        assert!(goals.iter().any(|goal| goal.package == "git"));
        assert!(
            goals
                .iter()
                .any(|goal| goal.package == "stow" && goal.strict),
            "legacy selection {bundle:?} must require Stow"
        );
        assert!(goals
            .iter()
            .all(|goal| goal.manager.as_deref() == Some("apt")));
    }
}
