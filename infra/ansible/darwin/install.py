"""Local babygirl route, called by ./install. No fleet inventory or roles."""

import argparse
import ctypes
import fcntl
import io
import json
import os
from pathlib import Path
import plistlib
import pwd
import re
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "infra/chezmoi/lib"))
sys.path.insert(0, str(REPO / "packages/opencode/dragon-integration/darwin"))

from darwin_home import (DIR, PACKAGES, PENDING, SOURCE, Home, Publication, folded,
                         inspect, sha256, unique_json, verify_tree)
from opencode_payload import MARKER, darwin_payload
from sync_manifest import directory_chain, encode, plan, require, safe_entry


HOST = "babygirl"
CLT = Path("/Library/Developer/CommandLineTools/usr/bin")
BREW = Path("/opt/homebrew")
DATA = Path("/System/Volumes/Data")
HOST_FILES = REPO / f"hosts/{HOST}/dotfiles"
NATIVE_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
COMPLETION = ".config/zsh/completions/_opencode"
CLI_CONFIG = ".config/opencode/cli.json"
NVIM_CONFIG = ".config/nvim"
NVIM_SOURCE = f"packages/nvim/{NVIM_CONFIG}"
OPENCODE_EDITOR = {
    f"packages/opencode/dragon-integration/nvim/{name}": f".config/dragon/opencode/nvim/{name}"
    for name in ("codecompanion.lua", "opencode.lua")
}
ZSH_FILES = frozenset({
    "aliases.zsh", "fzf.zsh", "init.zsh", "profile.zsh", "functions/app-launchers.zsh",
    "functions/file-utils.zsh", "functions/git-utils.zsh", "functions/misc-utils.zsh",
    "functions/rm-bg.zsh",
})
MAC_FILES = (".zprofile", ".config/zsh/babygirl.zsh", ".cargo/config.toml")
RELEASE_TARGETS = {"cargo-gc": ".cargo/bin/cargo-gc", "git-twig": ".local/bin/git-twig"}


def load_profile():
    inventory = unique_json((HERE / "inventory.json").read_bytes())
    require(set(inventory) == {"all"} and set(inventory["all"]) == {"hosts"} and
            set(inventory["all"]["hosts"]) == {HOST}, "Expected the isolated babygirl inventory")
    host = inventory["all"]["hosts"][HOST]
    require(set(host) == {"ansible_connection", "ansible_become", "darwin_arch",
                          "darwin_services", "darwin_manifests", "darwin_package_sets"} and
            host["ansible_connection"] == "local" and host["ansible_become"] is False and
            host["darwin_arch"] == "arm64" and host["darwin_services"] == [] and
            host["darwin_manifests"] == [
                "session-zsh.manifest", "app-opencode.manifest", "darwin-neovim.manifest",
            ],
            "Invalid babygirl inventory selection")
    packages = host["darwin_package_sets"]
    require(set(packages) == {"zsh", "opencode", "neovim", *RELEASE_TARGETS} and
            packages["zsh"] == {"fzf": "fzf", "fd": "fd", "zoxide": "zoxide", "direnv": "direnv",
                                  "ripgrep": "rg", "lsd": "lsd"} and
            packages["opencode"] == {"path": ".opencode/bin/opencode", "version": "2.4.3"} and
            packages["neovim"] == {"neovim": "nvim", "tree-sitter-cli": "tree-sitter"},
            "Unreviewed Darwin package selection")
    for package, target in RELEASE_TARGETS.items():
        pin = packages[package]
        require(set(pin) == {"version", "sha256", "member", "target"} and
                re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", pin["version"]) and
                re.fullmatch(r"[0-9a-f]{64}", pin["sha256"]) and
                pin["target"] == target and pin["member"] == f"./{package}",
                f"Invalid {package} release pin")
    return host


def run(argv, home=None, *, env=None, cwd="/", timeout=30):
    variables = {"PATH": NATIVE_PATH, "LC_ALL": "C", "HOME": str(home or "/var/empty")}
    if env:
        variables.update(env)
    return subprocess.run(argv, env=variables, cwd=cwd, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, check=True, timeout=timeout).stdout


def local_account(user):
    require(sys.platform == "darwin" and os.uname().machine == "arm64",
            "babygirl is local Darwin/arm64 only")
    require(os.getuid() == os.geteuid() != 0 and
            not any(os.environ.get(key) for key in ("SUDO_USER", "SUDO_UID", "SSH_CONNECTION",
                                                   "SSH_CLIENT", "SSH_TTY")),
            "Run locally as the current nonroot user without sudo or SSH")
    # AuthSession.h: fork/exec inherits the login's security session. Check
    # the OS session as well as environment, which can disappear in a subshell.
    security = ctypes.CDLL("/System/Library/Frameworks/Security.framework/Security")
    session_info = security.SessionGetInfo
    session_info.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32)]
    attributes = ctypes.c_uint32()
    caller_security_session = 0xFFFFFFFF
    session_is_root, session_has_graphics, session_is_remote = 0x0001, 0x0010, 0x1000
    status = session_info(caller_security_session, None, ctypes.byref(attributes))
    require(status == 0 and attributes.value & session_has_graphics and
            not attributes.value & (session_is_root | session_is_remote),
            "Run in the local macOS graphical login session, without SSH or remote execution")
    require(run(["/usr/sbin/scutil", "--get", "LocalHostName"]).strip() == HOST.encode(),
            "macOS LocalHostName is not babygirl")
    account = pwd.getpwuid(os.getuid())
    home = Path(account.pw_dir)
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", user) and user == account.pw_name and
            pwd.getpwnam(user).pw_uid == account.pw_uid and
            account.pw_dir == str(home) == os.environ.get("HOME") and home.parent == Path("/Users") and
            all(os.environ.get(key, user) == user for key in ("USER", "LOGNAME")),
            "--user, current UID and the account database HOME must agree")
    info = plistlib.loads(run(["/usr/sbin/diskutil", "info", "-plist", DATA]))
    require(info.get("FilesystemType") == "apfs", "Cannot prove the local APFS Data volume")
    return home


def check_environment(home, check_user):
    homes = {"CARGO_HOME": ".cargo", "RUSTUP_HOME": ".rustup"}
    if check_user:
        require(os.environ.get("NVIM_APPNAME", "nvim") == "nvim", "Use the default Neovim app name")
        homes.update(ZDOTDIR=".", XDG_CONFIG_HOME=".config", XDG_DATA_HOME=".local/share",
                     XDG_CACHE_HOME=".cache", XDG_STATE_HOME=".local/state")
    for key, suffix in homes.items():
        require(key not in os.environ or os.environ[key] == str(home / suffix),
                f"Unset {key} or use the standard account path")
    forbidden = {"CARGO_TARGET_DIR", "CARGO_BUILD_TARGET_DIR", "CARGO_BUILD_BUILD_DIR", "RUSTUP_TOOLCHAIN",
                 "CARGO_GC_KEEP", "CARGO_GC_MAX_SIZE", "GIT_EXEC_PATH", "DOTFILES_INVENTORY",
                 "DOTFILES_CHEZMOI_SYNC"}
    if check_user:
        forbidden.update({"OPENCODE_CLI_CONFIG_CONTENT", "OPENCODE_TEST_HOME",
                           "OPENCODE_SYSTEM_CONFIG_DIR", "OPENCODE_DISABLE_PLUGINS", "VIMINIT"})
        forbidden.update(key for key in os.environ if
                         key.startswith(("CHEZMOI_", "OPENCODE_CONFIG", "OPENCODE_EXPERIMENTAL")))
    for key in sorted(forbidden & os.environ.keys()):
        raise ValueError(f"Unset {key} before installing babygirl")


def native_binary(path, home):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid in (0, os.getuid()) and
            info.st_mode & 0o111 and not info.st_mode & 0o7022,
            f"Expected a trusted regular executable: {path}")
    kind = run(["/usr/bin/file", "-b", path], home)
    require(b"Mach-O 64-bit executable arm64" in kind, f"Native arm64 executable required: {path}")
    return path


def brew_file(formula, program):
    path = BREW / "bin" / program
    require(path.is_symlink(), f"Install or restore the reviewed Homebrew {formula} provider: {path}")
    resolved = path.resolve(strict=True)
    parts = resolved.relative_to(BREW / "Cellar" / formula).parts
    expected = ("libexec", "bin", program) if formula == "ansible" else ("bin", program)
    require(len(parts) >= 2 and parts[1:] in (("bin", program), expected) and
            os.access(resolved, os.X_OK), f"Foreign Homebrew entry: {path}")
    if formula == "ansible":
        version = re.match(r"(\d+)\.", parts[0])
        require(version is not None and int(version[1]) >= 9, "Homebrew Ansible 9 or later is required")
    return resolved


def rust_toolchain(home):
    personal = [home.info(".cargo/bin/" + tool) for tool in ("cargo", "rustc")]
    if any(personal):
        require(all(personal), "Incomplete native Rust provider in ~/.cargo/bin")
        rustup = home.path / ".cargo/bin/rustup"
        shim_dir = rustup.parent
        if home.info(".cargo/bin/rustup") is not None:
            native_binary(rustup, home.path)
            for name in ("cargo", "rustc"):
                proxy = shim_dir / name
                require(proxy.resolve(strict=True) == rustup if proxy.is_symlink() else
                        os.path.samefile(proxy, rustup), f"Unverified Rustup proxy: {name}")
            _, settings = home.read(".rustup/settings.toml")
            require(settings is not None, "Rustup needs an installed default arm64 toolchain")
            default = re.findall(rb'^default_toolchain = "([A-Za-z0-9._-]+-aarch64-apple-darwin)"$',
                                 settings, flags=re.MULTILINE)
            require(len(default) == 1, "Cannot identify one native Rustup default; see the runbook")
            relative = f".rustup/toolchains/{default[0].decode('ascii')}/bin"
            with home.directory(relative) as fd:
                require(fd is not None, "Install the selected Rustup toolchain before using ./install")
            # Call the installed binaries, never a proxy that can provision a toolchain.
            shim_dir = home.path / relative
        cargo, rustc = (native_binary(shim_dir / tool, home.path) for tool in ("cargo", "rustc"))
    else:
        if not (os.path.lexists(BREW / "bin/cargo") or os.path.lexists(BREW / "bin/rustc")):
            require(not (shutil.which("cargo") or shutil.which("rustc")),
                    "Unverified Rust provider on PATH; review it before provisioning another toolchain")
            raise ValueError("Native Cargo and rustc are required; see the minimal Rust prerequisite in the runbook")
        cargo, rustc = (native_binary(brew_file("rust", tool), home.path) for tool in ("cargo", "rustc"))
    for binary in (cargo, rustc):
        output = run([binary, "-vV"], home.path)
        version = re.search(rb"^release: (\d+)\.(\d+)\.(\d+)", output, flags=re.MULTILINE)
        require(version is not None and tuple(map(int, version.groups())) >= (1, 89, 0) and
                b"host: aarch64-apple-darwin" in output.splitlines(),
                f"Expected native Rust >= 1.89: {binary}")


def package_preflight(home, selection):
    packages = selection["darwin_package_sets"]
    pins = {name: packages[name] for name in RELEASE_TARGETS}
    publication = Publication(home, PACKAGES, {target: (0o700, None) for target in RELEASE_TARGETS.values()})
    pending = publication.preflight(pins)
    git_path = Path(run(["/usr/bin/git", "--exec-path"], home.path).decode().strip())
    git_version = re.match(rb"git version (\d+)\.(\d+)\.", run(["/usr/bin/git", "--version"], home.path))
    require(git_version is not None and tuple(map(int, git_version.groups())) >= (2, 40),
            "Apple Git >= 2.40 is required for Twig")
    require(git_path.is_absolute(), "Cannot resolve Apple Git's executable directory")
    search_path = [home.path / ".opencode/bin", home.path / ".cargo/bin", home.path / ".local/bin",
                   BREW / "bin", BREW / "sbin", git_path, *(Path(p) for p in os.get_exec_path() if p.startswith("/")),
                   Path("/usr/local/bin")]
    # Check the other normally selected Git exec path if the existing Brew Git is present.
    if os.path.lexists(BREW / "bin/git"):
        brew_git = native_binary(brew_file("git", "git"), home.path)
        search_path.append(Path(run([brew_git, "--exec-path"], home.path).decode().strip()))
    for name, target in RELEASE_TARGETS.items():
        intended = home.path / target
        for directory in search_path:
            candidate = directory / name
            require(candidate == intended or not os.path.lexists(candidate),
                    f"Foreign {name} command at {candidate}; preserve it for review")
    rust_toolchain(home)
    return publication, pins, pending


def user_providers(home, selection):
    packages = selection["darwin_package_sets"]
    zsh_version = run(["/bin/zsh", "--version"], home.path)
    version = re.match(rb"zsh (\d+)\.(\d+)", zsh_version)
    require(version is not None and tuple(map(int, version.groups())) >= (5, 9),
            "Apple Zsh 5.9 or later is required")
    for formula, tool in (packages["zsh"] | packages["neovim"]).items():
        binary = native_binary(brew_file(formula, tool), home.path)
        for directory in (".opencode/bin", ".cargo/bin", ".local/bin"):
            candidate = home.path / directory / tool
            require(not os.path.lexists(candidate) or candidate.resolve(strict=True) == binary,
                    f"Foreign {tool} command would shadow the selected provider: {candidate}")
        if tool == "fzf":
            require(b"fzf" in run([binary, "--zsh"], home.path), "fzf must support native Zsh integration")
        elif tool == "tree-sitter":
            version = re.match(rb"tree-sitter (\d+)\.(\d+)\.(\d+)(?:\s|$)",
                               run([binary, "--version"], home.path))
            require(version is not None and tuple(map(int, version.groups())) >= (0, 26, 1),
                    "Tree-sitter CLI 0.26.1 or later is required by nvim-treesitter")
    opencode = packages["opencode"]
    require(home.info(opencode["path"]) is not None,
            "Existing native OpenCode V2.4.3 is required at ~/.opencode/bin/opencode")
    binary = native_binary(home.path / opencode["path"], home.path)
    require(run([binary, "--version"], home.path).strip() == b"opencode v" + opencode["version"].encode(),
            "The selected OpenCode command must be V2.4.3; its runtime is independently owned")
    completion = run([binary, "--completions", "zsh"], home.path)
    require(completion.startswith(b"#compdef opencode\n") and b"_opencode()" in completion and
            b"--get-yargs-completions" not in completion and len(completion) < 256 * 1024,
            "OpenCode did not produce the native V2 Zsh completion")
    return completion


def user_payload(home, selection, completion):
    manifests = [REPO / "infra/chezmoi/manifests" / name for name in selection["darwin_manifests"]]
    selected, _ = plan(REPO, manifests, HOST, home.path / SOURCE)
    require(all(kind != "symlink" for _, kind in selected.values()), "Darwin payload links are unsupported")
    payload = darwin_payload(selected)
    packages = selection["darwin_package_sets"]
    editor_specs = OPENCODE_EDITOR if {"neovim", "opencode"} <= packages.keys() else {}
    for mapping, (path, kind) in selected.items():
        if kind != "regular":
            continue
        rel = path.relative_to(REPO).as_posix()
        if rel in ("packages/zsh/.zshenv", "packages/zsh/.zshrc"):
            target = path.name
        elif rel.startswith("packages/zsh/.config/zsh/"):
            suffix = rel.removeprefix("packages/zsh/.config/zsh/")
            if suffix not in ZSH_FILES:
                continue
            target = ".config/zsh/" + suffix
        elif rel.startswith(NVIM_SOURCE + "/"):
            target = NVIM_CONFIG + rel.removeprefix(NVIM_SOURCE)
        elif rel in editor_specs:
            target = editor_specs[rel]
        else:
            continue
        data = path.read_bytes()
        safe_entry(path, kind, mapping, home.path / SOURCE, content=data)
        require(target not in payload, f"Duplicate user path: {target}")
        payload[target] = (0o600, data)
    require({".zshrc", ".zshenv", MARKER, *(".config/zsh/" + name for name in ZSH_FILES)} <= payload.keys(),
            "Missing a required shared Zsh module or OpenCode marker")
    require({f"{NVIM_CONFIG}/init.lua", f"{NVIM_CONFIG}/lua/dragon_plugins.lua",
             f"{NVIM_CONFIG}/doc/kickstart.txt", *editor_specs.values()} <= payload.keys(),
            "Missing a required Neovim file or editor spec")
    for name in MAC_FILES:
        path = HOST_FILES / name
        directory_chain(path, "babygirl source")
        require(stat.S_ISREG(path.lstat().st_mode), f"Expected a regular babygirl payload: {name}")
        payload[name] = (0o600, path.read_bytes())
    payload[COMPLETION] = (0o600, completion)
    return payload


def user_admission(home, user, payload):
    # These are runtime locations, not publication destinations.
    for location in (".cache", ".local/state"):
        with home.directory(location):
            pass
    for name in (".zlogin", ".zlogout", ".zcompdump.zwc", ".cargo/config",
                 ".config/chezmoi/chezmoi.toml", ".config/chezmoi/chezmoi.json",
                 ".config/chezmoi/chezmoi.jsonc", ".config/chezmoi/chezmoi.yaml",
                 ".config/chezmoi/chezmoi.yml", "opencode.json", "opencode.jsonc",
                 ".opencode/opencode.json", ".opencode/opencode.jsonc", ".opencode/agents",
                 ".opencode/agent", ".opencode/commands", ".opencode/command", ".opencode/skills",
                 ".opencode/skill", ".opencode/plugins", ".opencode/plugin", ".opencode/modes",
                 ".opencode/mode"):
        home.absent(name)
    for name in ("/Library/Application Support/opencode", "/Library/Managed Preferences/ai.opencode.managed.plist",
                 f"/Library/Managed Preferences/{user}/ai.opencode.managed.plist",
                 "/private/etc/zshenv", "/private/etc/zshenv.zwc", "/private/etc/zprofile.zwc",
                 "/private/etc/zshrc.zwc", "/private/etc/zlogin.zwc"):
        require(not os.path.lexists(name), f"Conflicting system input: {name}")
    for name in (".zlogin.zwc", ".zlogout.zwc", ".config/zsh.zwc", ".zshenv.zwc", ".zprofile.zwc", ".zshrc.zwc"):
        home.absent(name)
    for root in (".config/zsh", ".config/opencode", NVIM_CONFIG):
        allow = {name.removeprefix(root + "/") for name in payload if name.startswith(root + "/")}
        if root == ".config/opencode":
            allow.update({"cli.json", "themes", "tui.json", "service.json"})
            with home.directory(root + "/themes") as fd:
                if fd is not None:
                    for name in os.listdir(fd):
                        require(name.endswith(".json"), f"Unreviewed OpenCode theme: {name}")
                        _, theme = home.file(fd, name)
                        require(theme is not None and isinstance(unique_json(theme), dict),
                                f"Invalid OpenCode theme: {name}")
                        allow.add("themes/" + name)
        elif root == NVIM_CONFIG:
            # Lazy and :helptags manage these files outside the static receipt.
            for name in ("lazy-lock.json", "doc/tags"):
                home.read(f"{root}/{name}")
                allow.add(name)
        verify_tree(home, root, allow)
    _, cli = home.read(CLI_CONFIG)
    if cli is not None:
        value = unique_json(cli)
        require(isinstance(value, dict) and not value.get("plugins") and
                isinstance(value.get("session", {}), dict) and
                value.get("session", {}).get("permissions") != "autoaccept",
                "Existing OpenCode cli.json needs review: plugins or automatic permissions")


def render_user(workspace, home, payload, chezmoi):
    source = {}
    spellings = {}
    for target, (mode, data) in payload.items():
        for part in (Path(target), *Path(target).parents):
            spelling = str(part)
            require(spellings.setdefault(folded(spelling), spelling) == spelling,
                    f"Case/Unicode collision in payload: {spelling}")
        parent, name = os.path.split(target)
        attributes = "private_executable_" if mode & 0o111 else "private_"
        encoded = "/".join([*(encode(p) for p in Path(parent).parts), attributes + encode(name)])
        require(encoded not in source, f"Duplicate chezmoi source: {encoded}")
        source[encoded] = (mode, data)
    publication = Publication(home, SOURCE,
                              {name: (mode, sha256(data)) for name, (mode, data) in payload.items()},
                              {name: (mode, sha256(data)) for name, (mode, data) in source.items()})
    if workspace is None:
        return publication, None
    root = workspace / "user-source"
    root.mkdir(mode=0o700)
    for name, (mode, data) in source.items():
        stage_file(root / name, data, mode)
    config = workspace / "chezmoi.toml"
    config.write_text("umask = 0o077\n")
    destination = workspace / "user-render"
    destination.mkdir()
    run([chezmoi, "--config", config, "--source", root, "--destination", destination,
         "--persistent-state", workspace / "chezmoi.db", "--cache", workspace / "chezmoi-cache",
         "--no-tty", "--error-on-conflict", "apply"], workspace,
        env={"TMPDIR": str(workspace)}, cwd=workspace, timeout=120)
    verify_tree(home, str(destination.relative_to(home.path)), set(payload))
    destination.rename(root / PENDING)
    return publication, root


def stage_file(path, data, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(), mode)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def release_binary(archive, package, pin):
    require(sha256(archive) == pin["sha256"], f"SHA-256 mismatch: {package}")
    documents = {"./LICENSE", "./README.md", "./CHANGELOG.md"}
    if package == "git-twig":
        documents.add("./git-twig.1")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        members = tar.getmembers()
        contents = {entry.name: entry for entry in members}
        require(len(members) == len(contents) and set(contents) == {".", pin["member"], *documents} and
                contents["."].isdir() and
                all(contents[name].type in (tarfile.REGTYPE, tarfile.AREGTYPE) and
                    0 < contents[name].size < 8 * 1024 * 1024 for name in contents.keys() - {"."}),
                f"Unexpected tar members: {package}")
        data = tar.extractfile(contents[pin["member"]]).read()
    require(len(data) >= 32 and struct.unpack_from("<IIII", data)[:2] == (0xFEEDFACF, 0x0100000C) and
            struct.unpack_from("<I", data, 12)[0] == 2, f"Not a thin arm64 Mach-O executable: {package}")
    return data


def publish_packages(workspace, home, selection):
    require(workspace.parent == home.path and re.fullmatch(r"\.dragonarchy-babygirl\.[a-z0-9_]+", workspace.name),
            "Packages must use the private ./install workspace")
    with home.directory(workspace.name) as fd:
        require(fd is not None and stat.S_IMODE(os.fstat(fd).st_mode) == 0o700,
                "Missing private package workspace")
    publication, pins, pending = package_preflight(home, selection)
    if pending is None:
        root = workspace / "package-receipt"
        root.mkdir()
        for name, pin in pins.items():
            path = workspace / f"{name}.tar.gz"
            version = "v" + pin["version"]
            url = f"https://github.com/leostera/{name}/releases/download/{version}/{name}-{version}-aarch64-apple-darwin.tar.gz"
            run(["/usr/bin/curl", "--disable", "--proto", "=https", "--proto-redir", "=https",
                 "--fail", "--silent", "--show-error", "--location", "--max-filesize", "8388608",
                 "--max-time", "120", "--output", path, url], workspace, timeout=130)
            require(path.stat().st_size <= 8 * 1024 * 1024, f"Oversized archive: {name}")
            data = release_binary(path.read_bytes(), name, pin)
            stage_file(root / PENDING / pin["target"], data, 0o700)
        publication.publish_receipt(root, pins)
    if publication.finish(pins):
        print("Published native packages")
    else:
        print("Native package receipts verified")


def ansible_packages(workspace, home, user, ansible):
    config = workspace / "ansible.cfg"
    config.write_text("[defaults]\nretry_files_enabled = False\nhost_key_checking = True\n")
    variables = workspace / "ansible-vars.json"
    # JSON avoids shell parsing of paths by Ansible.
    variables.write_text(json.dumps({"darwin_home": str(home), "darwin_user": user,
                                     "darwin_workspace": str(workspace)}))
    output = run([ansible, "--inventory", HERE / "inventory.json", "--limit", HOST,
                  "--connection", "local", "--extra-vars", "@" + str(variables),
                  HERE / "packages.yml"], workspace,
                 env={"ANSIBLE_CONFIG": str(config), "ANSIBLE_HOME": str(workspace / "ansible"),
                      "ANSIBLE_LOCAL_TEMP": str(workspace / "ansible-local"),
                      "ANSIBLE_REMOTE_TEMP": str(workspace / "ansible-local-module"),
                      "TMPDIR": str(workspace), "LC_ALL": "en_US.UTF-8"}, cwd=workspace, timeout=360)
    print(output.decode(), end="")


def converge(args, home, selection):
    packages, pins, pending_packages = package_preflight(home, selection)
    completion = user_providers(home, selection)
    if args.system_only:
        pending_user = payload = chezmoi = None
    else:
        payload = user_payload(home, selection, completion)
        user_admission(home, args.user, payload)
        chezmoi = native_binary(brew_file("chezmoi", "chezmoi"), home.path)
        publication, _ = render_user(None, home, payload, chezmoi)
        pending_user = publication.preflight({})
    if args.user_only:
        require(pending_packages == {}, "Install the selected packages before --user-only")
    ansible = None
    if not args.user_only and pending_packages != {}:
        ansible = brew_file("ansible", "ansible-playbook")

    if args.dry_run:
        print("babygirl: local Darwin/arm64, APFS Data volume; services: none")
        print("Selected: Zsh, OpenCode V2, Neovim, cargo-gc v0.1, git-twig v0.6.0")
        if not args.user_only:
            print("Packages:", "verify installed receipts" if pending_packages == {} else
                  "publish the pinned cargo-gc and git-twig binaries as needed")
        if payload is not None:
            print("User:", "verify installed receipts" if pending_user == {} else
                  f"publish the guarded chezmoi source and {len(payload)} declared paths as needed")
        return
    if pending_packages == {} and (payload is None or pending_user == {}):
        print("babygirl: selected receipts verified; no changes")
        return

    with tempfile.TemporaryDirectory(prefix=".dragonarchy-babygirl.", dir=home.path) as work:
        workspace = Path(work)
        stage = None
        if payload is not None and pending_user is None:
            publication, stage = render_user(workspace, home, payload, chezmoi)
            # Validate all rendered identities before the package playbook can publish.
            for name, (mode, data) in payload.items():
                record, _ = home.read(str((stage / PENDING / name).relative_to(home.path)))
                require(record is not None and record["sha256"] == sha256(data) and record["mode"] == mode,
                        f"Unexpected chezmoi output: {name}")
        if ansible is not None:
            ansible_packages(workspace, home.path, args.user, ansible)
        require(packages.preflight(pins) == {}, "Package publication did not verify")
        if payload is not None:
            user_admission(home, args.user, payload)
            if stage is not None:
                publication.publish_receipt(stage, {})
            if publication.finish({}, last=MARKER, check_last=lambda: user_admission(home, args.user, payload)):
                print("Published babygirl chezmoi source and dotfiles")
        print("babygirl: selected receipts verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user", required=True)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--user-only", action="store_true")
    scope.add_argument("--system-only", action="store_true")
    scope.add_argument("--publish-packages", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    require(sys.version_info >= (3, 9), "Python 3.9 or newer is required")
    require(not (args.publish_packages and args.dry_run), "Package publication is apply-only")
    account_home = local_account(args.user)
    check_environment(account_home, not (args.system_only or args.publish_packages))
    selection = load_profile()
    os.umask(0o077)
    users = os.open("/Users", DIR)
    try:
        observed = inspect(users, account_home.name)
        require(observed is not None and stat.S_ISDIR(observed.st_mode), "Expected a real account HOME")
        fd = os.open(account_home.name, DIR, dir_fd=users)
        try:
            require(os.path.samestat(observed, os.fstat(fd)) and os.fstat(fd).st_dev == DATA.stat().st_dev,
                    "The account HOME must be on the local APFS Data volume")
            home = Home(account_home, fd)
            if args.publish_packages:
                # The public installer keeps the exclusive HOME lock during this child play.
                publish_packages(args.publish_packages, home, selection)
            else:
                lock = fcntl.LOCK_SH if args.dry_run else fcntl.LOCK_EX
                fcntl.flock(fd, lock | fcntl.LOCK_NB)
                converge(args, home, selection)
        finally:
            os.close(fd)
    finally:
        os.close(users)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError,
            tarfile.TarError, plistlib.InvalidFileException) as error:
        if isinstance(error, subprocess.CalledProcessError) and error.stdout:
            print(error.stdout.decode(errors="replace"), file=sys.stderr, end="")
        sys.exit(f"babygirl: {error}")
