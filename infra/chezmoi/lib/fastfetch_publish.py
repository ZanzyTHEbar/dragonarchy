"""Witnessed no-clobber publication for selected config leaves."""

from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import stat

from sync_manifest import require


FORMER_INPUT = '.config/dragon/defaults/fastfetch.jsonc'
PRIVATE = '.dragonarchy'
DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
READ = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOATIME


@dataclass(frozen=True)
class Layout:
    name: str
    source: str
    default: str
    config: str
    private: str = PRIVATE
    conflicting_sibling: str = ''

    @property
    def state(self):
        return str(Path(self.default).with_name(self.private))

    def fail(self, detail):
        return f'{self.name} {detail}; preserve the default and publisher state for inspection'


FASTFETCH = Layout('Fastfetch', '.dragonarchy-fastfetch.jsonc', '.config/fastfetch/config.jsonc', 'fastfetch.jsonc')
YAZI_KEYMAP = Layout('Yazi keymap', '.dragonarchy-yazi-keymap.toml', '.config/yazi/keymap.toml', 'keymap.toml')
YAZI_CONFIG = Layout('Yazi config', '.dragonarchy-yazi.toml', '.config/yazi/yazi.toml', 'yazi.toml',
                     private='.dragonarchy-config')
ZSHRC = Layout('Core .zshrc', '.dragonarchy-zshrc.zsh', '.zshrc', 'zshrc', private='.dragonarchy-zshrc')
ZSHENV = Layout('Core .zshenv', '.dragonarchy-zshenv.zsh', '.zshenv', 'zshenv', private='.dragonarchy-zshenv')
NVIM_INIT = Layout('Neovim init.lua', '.dragonarchy-nvim-init.lua', '.config/nvim/init.lua', 'init.lua',
                   private='.dragonarchy-init')
NVIM_PLUGINS = Layout('Neovim dragon_plugins.lua', '.dragonarchy-nvim-dragon-plugins.lua',
                      '.config/nvim/lua/dragon_plugins.lua', 'dragon_plugins.lua',
                      private='.dragonarchy-dragon-plugins')
NVIM_HEALTH = Layout('Neovim Kickstart health.lua', '.dragonarchy-nvim-kickstart-health.lua',
                     '.config/nvim/lua/kickstart/health.lua', 'kickstart-health.lua',
                     private='.dragonarchy-health')
NVIM_SNACKS = Layout('Neovim Snacks snacks.lua', '.dragonarchy-nvim-snacks.lua',
                     '.config/nvim/lua/custom/plugins/snacks.lua', 'snacks.lua',
                     private='.dragonarchy-snacks')
CARGO_GC = Layout('Cargo-GC config', '.dragonarchy-cargo-gc.toml', '.cargo/config.toml', 'config.toml',
                  private='.dragonarchy-cargo-gc', conflicting_sibling='config')
OPENCODE_V2 = Layout(
    'OpenCode V2 config', '.dragonarchy-opencode-v2.json', '.config/opencode/opencode.json', 'opencode.json',
    private='.dragonarchy-opencode-v2', conflicting_sibling='opencode.jsonc',
)
STATE = FASTFETCH.state


def inode(info):
    return [info.st_dev, info.st_ino]


def signature(info):
    return inode(info) + [info.st_mode, info.st_uid, info.st_gid, info.st_nlink,
                          info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def entry(parent, name):
    try:
        return os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return None


@contextmanager
def directory(path, fail, *, home=None, create=False, optional=False, skip_redirected=False):
    # Only the target directories below the home can be created.
    with ExitStack() as stack:
        parent = os.open('/', DIR)
        stack.callback(os.close, parent)
        current = Path('/')
        for part in path.parts[1:]:
            if home is not None and (current == home or home in current.parents):
                safe_directory(os.fstat(parent), fail)
                if create and entry(parent, part) is None:
                    os.mkdir(part, mode=0o755, dir_fd=parent)
                    os.fsync(parent)
            try:
                parent = os.open(part, DIR, dir_fd=parent)
            except FileNotFoundError:
                if optional:
                    yield None
                    return
                raise
            except NotADirectoryError as error:
                if skip_redirected:
                    yield None
                    return
                raise ValueError(fail(f'non-directory or redirected ancestor: {current / part}')) from error
            stack.callback(os.close, parent)
            current /= part
        yield parent


def safe_directory(info, fail, *, private=False):
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
            and (stat.S_IMODE(info.st_mode) == 0o700 if private else not info.st_mode & 0o022),
            fail('directory has unsafe ownership or permissions'))


def read_regular(parent, name, fail, *, mode=None):
    before = entry(parent, name)
    require(before is not None and stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid == os.geteuid()
            and (mode is None or stat.S_IMODE(before.st_mode) == mode),
            fail(f'file is missing or has unsafe metadata: {name}'))
    with os.fdopen(os.open(name, READ, dir_fd=parent), 'rb') as stream:
        require(signature(os.fstat(stream.fileno())) == signature(before)
                and not os.listxattr(stream.fileno()), fail(f'file changed or has xattrs: {name}'))
        data = stream.read()
        after = entry(parent, name)
        require(after is not None and signature(after) == signature(before)
                == signature(os.fstat(stream.fileno())), fail(f'file changed during read: {name}'))
    return before, data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def selected_input(source, owned, layout):
    record = owned.get(layout.source)
    with directory(source, layout.fail) as parent:
        if record is None:
            require(entry(parent, layout.source) is None,
                    layout.fail('input is not selected by the reconciled generation'))
            return None
        info, data = read_regular(parent, layout.source, layout.fail)
        require(record == ('f', format(stat.S_IMODE(info.st_mode), 'o'), digest(data)),
                layout.fail('input differs from the reconciled generation'))
        return data


def write_new(parent, name, data):
    with os.fdopen(os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                           0o600, dir_fd=parent), 'wb') as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(data(os.fstat(stream.fileno())) if callable(data) else data)
        stream.flush()
        os.fsync(stream.fileno())
        return os.fstat(stream.fileno())


class Publisher:
    def __init__(self, home, data, layout):
        self.home = home
        self.public = Path(layout.default).name
        self.path = home / Path(layout.default).parent
        self.config = layout.config
        self.conflicting_sibling = layout.conflicting_sibling
        self.private = layout.private
        self.link = f'{self.private}/{self.config}'
        self.fail = layout.fail
        self.data = data
        self.prior = self.inspect()

    @contextmanager
    def slots(self, *, create=False):
        with directory(self.path, self.fail, home=self.home if self.data is not None else None,
                       optional=not create, create=create, skip_redirected=self.data is None) as parent:
            if parent is None:
                yield None, None
                return
            if self.data is not None:
                safe_directory(os.fstat(parent), self.fail)
            if create:
                # The private directory is the first durable creation intent.
                # Nothing ever claims a pre-existing empty directory.
                try:
                    os.mkdir(self.private, mode=0o700, dir_fd=parent)
                except FileExistsError as error:
                    raise ValueError(self.fail('publisher state appeared during no-clobber creation')) from error
                os.fsync(parent)
            elif entry(parent, self.private) is None:
                yield parent, None
                return
            info = entry(parent, self.private)
            require(info is not None and stat.S_ISDIR(info.st_mode),
                    self.fail('publisher state is not a real directory'))
            state = os.open(self.private, DIR, dir_fd=parent)
            try:
                if self.data is None:
                    safe_directory(os.fstat(parent), self.fail)
                safe_directory(os.fstat(state), self.fail, private=True)
                require(not os.listxattr(state), self.fail('publisher directory has xattrs'))
                yield parent, state
            finally:
                os.close(state)

    def link_evidence(self, parent, state):
        default = entry(parent, self.public)
        witness = entry(state, 'link')
        require(default is not None and witness is not None and stat.S_ISLNK(witness.st_mode)
                and witness.st_uid == os.geteuid() and witness.st_nlink == 2
                and signature(default) == signature(witness)
                and os.readlink('link', dir_fd=state) == self.link,
                self.fail('default is missing or differs from the published link'))
        return signature(witness)

    def observe(self, parent, state):
        if parent is not None and self.conflicting_sibling:
            require(entry(parent, self.conflicting_sibling) is None,
                    self.fail(f'conflicts with {self.path / self.conflicting_sibling}'))
        if state is None:
            require(self.data is None or parent is None or entry(parent, self.public) is None,
                    self.fail('default already exists without an ownership receipt'))
            return None
        require(set(os.listdir(state)) == {'link', self.config, 'receipt'},
                self.fail('publisher state is unknown or interrupted'))
        receipt_info, raw = read_regular(state, 'receipt', self.fail, mode=0o600)
        info, data = read_regular(state, self.config, self.fail, mode=0o600)
        expected = self.record(parent, state, self.link_evidence(parent, state), info, data)
        require(raw == self.encode(expected | {'receipt': inode(receipt_info)}),
                self.fail('receipt does not match the published link, input and receipt inode'))
        return expected, signature(receipt_info)

    def inspect(self):
        with self.slots() as (parent, state):
            return self.observe(parent, state)

    @staticmethod
    def encode(record):
        return json.dumps(record, sort_keys=True, separators=(',', ':')).encode('ascii') + b'\n'

    @staticmethod
    def record(parent, state, link, info, data):
        return {'schema': 1, 'parent': inode(os.fstat(parent)), 'state': inode(os.fstat(state)),
                'link': link, 'config': signature(info), 'digest': digest(data)}

    def publish(self):
        # Also check after bulk apply. The source lock serializes all supported
        # publishers, not unrelated processes running as the account owner.
        fail = self.fail
        require(self.inspect() == self.prior, fail('publisher state changed during bulk apply'))
        if self.data is None or (self.prior and self.prior[0]['digest'] == digest(self.data)):
            return
        with self.slots(create=self.prior is None) as (parent, state):
            if self.prior is None:
                require(not os.listdir(state), fail('unexpected files in the new publisher directory'))
                created = write_new(state, self.config, self.data)
                os.symlink(self.link, 'link', dir_fd=state)
                os.fsync(state)
                with ExitStack() as stack:
                    witness = os.open('link', os.O_PATH | os.O_NOFOLLOW, dir_fd=state)
                    stack.callback(os.close, witness)
                    try:
                        # Link the symlink itself. The kernel refuses every
                        # occupied destination, including a dangling symlink.
                        os.link('link', self.public, src_dir_fd=state,
                                dst_dir_fd=parent, follow_symlinks=False)
                    except FileExistsError as error:
                        raise ValueError(fail('default appeared during no-clobber publication')) from error
                    link = self.link_evidence(parent, state)
                    require(link == signature(os.fstat(witness)), fail('published link was replaced'))
                os.fsync(parent)
            else:
                require(self.observe(parent, state) == self.prior,
                        fail('publisher state changed before updating the private input'))
                # An extra file, or a current input differing from the old
                # receipt, leaves an interrupted operation that cannot resume.
                created = write_new(state, 'next', self.data)
                os.fsync(state)
                current = entry(state, self.config)
                require(current is not None and signature(current) == self.prior[0]['config']
                        and self.link_evidence(parent, state) == self.prior[0]['link'],
                        fail('default or private input changed while staging an update'))
                os.replace('next', self.config, src_dir_fd=state, dst_dir_fd=state)
                link = self.link_evidence(parent, state)
                require(link == self.prior[0]['link'], fail('published link changed during input update'))
            info, data = read_regular(state, self.config, fail, mode=0o600)
            require(inode(info) == inode(created) and data == self.data, fail('published input was replaced'))
            os.fsync(state)
            record = self.record(parent, state, link, info, data)
            write_new(state, 'receipt.next', lambda info: self.encode(record | {'receipt': inode(info)}))
            os.replace('receipt.next', 'receipt', src_dir_fd=state, dst_dir_fd=state)
            os.fsync(state)
        observed = self.inspect()
        require(observed is not None and observed[0] == record, fail('publication was redirected or replaced'))
