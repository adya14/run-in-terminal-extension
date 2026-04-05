# Select → Run in Terminal

A Chrome extension that lets you **right-click any selected text** on any webpage and run it in your terminal — without ever leaving Chrome.

---

## Features

- **Single terminal open** → command runs immediately
- **Multiple free terminals open** → hover "Run in Terminal" to pick which one
- **No terminal open** → opens a new terminal and runs the command
- **sudo / admin commands** → prompts for password in a Chrome popup (never leaves the browser)
- **Never steals focus** — you stay on the Chrome window while the command runs
- **Toast notification** in the page for success/error feedback

---

## File Structure

```
terminal-extension/
├── manifest.json                    # Chrome extension manifest
├── background.js                    # Service worker: menus, logic, sudo detection
├── content.js                       # Injected toast notifications
├── sudo_prompt.html / .js           # Password popup for elevated commands
├── run_in_terminal_mac.py           # macOS native host
├── run_in_terminal_windows.py       # Windows native host
├── com.select.runterminal.json      # macOS native messaging manifest template
├── com.select.runterminal.win.json  # Windows native messaging manifest template
├── install_mac.sh                   # macOS one-command installer
└── install_windows.bat              # Windows one-command installer
```

---

## Installation

### Step 1 — Load the Chrome Extension

1. Open Chrome and go to `chrome://extensions`
2. Enable **Developer mode** (top right toggle)
3. Click **Load unpacked** and select this folder
4. Copy your **Extension ID** (shown under the extension name)

---

### Step 2 — Install the Native Host

#### macOS

```bash
bash install_mac.sh YOUR_EXTENSION_ID
```

Requires Python 3 (pre-installed on macOS 12+). The script will ask for your sudo password once to copy files to `/usr/local/lib/run-in-terminal/`.

#### Windows

1. Right-click `install_windows.bat` → **Run as Administrator**
2. Pass your extension ID when prompted, or edit the script

Requires Python 3 — download from [python.org](https://python.org) and add to PATH.

---

## How It Works

### No terminals open
A new Terminal window opens (minimized on Windows, background on macOS) and the command runs there.

### One free terminal
The command is sent to that terminal directly. You stay on Chrome.

### Multiple free terminals
Hovering "Run in Terminal" shows a submenu listing all idle terminals by name. Click one to run there.

### sudo / admin commands
Detected automatically (commands starting with `sudo`, `su`, `net start`, `sc`, `reg add`, `runas`, etc.). A Chrome popup appears asking for your password. The command then runs with the password piped to `sudo -S` (macOS) or via elevation (Windows).

---

## Windows Notes

- **Existing terminal injection** uses [AutoHotkey](https://www.autohotkey.com/) if installed. Without it, a new terminal opens instead.
- **Elevation** uses [gsudo](https://github.com/gerardog/gsudo) if installed, otherwise PowerShell `Start-Process -Verb RunAs`.
- For the best experience on Windows, install both AutoHotkey and gsudo.

---

## Security Notes

- Passwords entered in the sudo popup are sent only to the native host process on your local machine — they never leave your device.
- The native host only accepts connections from your specific extension ID.
- Always review selected text before running it as a command.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| "Native host error" on first run | Run the installer script for your OS |
| Extension ID mismatch | Re-run installer with the correct ID from `chrome://extensions` |
| Commands not reaching terminal on macOS | Make sure Terminal.app has Accessibility permissions: System Settings → Privacy → Automation |
| Python not found | Install Python 3 and ensure it's in your PATH |