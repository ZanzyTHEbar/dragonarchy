# Dragon CLI

A unified command-line interface for managing themes, system utilities, and configurations across your dotfiles setup.

## Quick Start

```bash
# Launch interactive menu
dragon-cli

# Direct commands
dragon-cli theme        # Theme management
dragon-cli cursors      # Cursor theme selection
dragon-cli fonts        # Font selection
dragon-cli keybindings  # Keybindings reference
dragon-cli power        # Power menu
dragon-cli background   # Change wallpaper
```

## Features

### Theme Management
- On the managed desktop, `dragon-cli theme` opens the Walker theme gallery.
- **Pick**: Choose from installed themes
- **Install**: Install new themes from git repositories
- **Update**: Update existing themes
- **Remove**: Remove installed themes
- **Change Background**: Set wallpaper

### Cursor Themes
- Browse and select cursor themes
- Preview installed cursors
- Apply system-wide or per-user

### Utilities
- **Web Apps**: Web application launcher
- **Docker DBs**: Database container management
- **Secrets**: Passage is the managed password manager.
- **Add Migration**: Migration script generator

### System Management
- **Update**: Update packages and system
- **Setup**: Run host-specific setup
- **Power Menu**: Shutdown, reboot, suspend options
- **Keybindings**: View keyboard shortcuts
- **Font Menu**: Select system fonts

## Usage

### Interactive Mode

Simply run without arguments to launch the interactive menu:

```bash
dragon-cli
```

Use arrow keys to navigate and Enter to select options.

### Direct Commands

Access specific features directly:

```bash
# Theme management
dragon-cli theme

# Cursor themes
dragon-cli cursor
dragon-cli cursors

# Font selection
dragon-cli font
dragon-cli fonts

# Change wallpaper
dragon-cli background

# Keyboard shortcuts reference
dragon-cli keybindings

# Power options
dragon-cli power
```

## SDDM Theme Management

SDDM is not a `dragon-cli` runtime action. Select it on the controller and
converge the explicit inventory host as described in
[SDDM Theme Selection](../../docs/SDDM_THEME.md).

## Requirements

- `gum` - For interactive menus and prompts
- `bash` - Shell environment
- `stow` - Dotfiles management (for installation)
- `sddm` - Display manager (for SDDM theme features)

Install gum:
```bash
# Arch Linux
sudo pacman -S gum

# Other systems
# See: https://github.com/charmbracelet/gum
```

## Installation

Dragon CLI is installed automatically with the dotfiles:

```bash
./install.sh
```

The script is stowed from `packages/dragon-cli/.local/share/dragon/dragon-cli` to `~/.local/share/dragon/dragon-cli`.

Ensure `~/.local/share/dragon` is in your PATH, or create an alias:

```bash
# Add to ~/.zshrc or ~/.bashrc
alias dragon-cli="~/.local/share/dragon/dragon-cli"
```

## File Structure

```
packages/dragon-cli/
└── .local/
    └── share/
        └── dragon/
            └── dragon-cli@ → ../../../../../scripts/dragon-cli

scripts/
├── dragon-cli (main script)
├── theme-manager/
│   ├── theme-set
│   ├── theme-install
│   ├── theme-update
│   ├── theme-remove
│   └── cursors/
│       └── cursor-menu
└── utilities/
    ├── verify-sddm-setup.sh
    ├── web-apps.sh
    ├── docker-dbs.sh
    └── secrets.sh
```

## Menu Structure

```
Main Menu
├── Theme
│   ├── Pick
│   ├── Install
│   ├── Update
│   ├── Remove
│   ├── Change Background
├── Cursors
├── Utilities
│   ├── Web Apps
│   ├── Docker DBs
│   ├── Secrets
│   └── Add Migration
├── Update
├── Setup
├── Power Menu
├── Keybindings
├── Font Menu
└── Exit
```

## Configuration

Dragon CLI automatically detects script locations using symlink resolution. No manual configuration is required.

The managed SDDM role owns its system configuration; see the controller
selection guide above.

## Troubleshooting

### "Command not found"

Ensure the script is installed and in your PATH:

```bash
# Check if file exists
ls -la ~/.local/share/dragon/dragon-cli

# Add to PATH (add to ~/.zshrc)
export PATH="$HOME/.local/share/dragon:$PATH"

# Or create an alias
alias dragon-cli="~/.local/share/dragon/dragon-cli"
```

### "gum: command not found"

Install the gum dependency:

```bash
sudo pacman -S gum  # Arch Linux
# Or see: https://github.com/charmbracelet/gum
```

### Scripts not found

Verify the symlink structure:

```bash
ls -la ~/.local/share/dragon/dragon-cli
# Should point to: ../../../../../scripts/dragon-cli

ls -la ~/dotfiles/scripts/dragon-cli
# Should be executable
```

Re-run the install script if needed:

```bash
cd ~/dotfiles
./install.sh --dotfiles-only
```

## Development

### Adding New Menu Options

Edit `scripts/dragon-cli` (changes automatically reflect in the package due to symlink):

1. Add direct command handler in the `case` statement at the top
2. Add menu option in appropriate menu function
3. Create handler function if needed
4. Test with `bash scripts/dragon-cli`

## See Also

- [DRAGON_CLI_SDDM_THEMES.md](../../docs/DRAGON_CLI_SDDM_THEMES.md) - Detailed SDDM feature documentation
- Main dotfiles README: [../../README.md](../../README.md)

## License

Part of the personal dotfiles collection. Use freely for your own dotfiles setup.
