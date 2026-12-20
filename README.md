# Quick Write Terminal Paste

A small PowerShell script for Windows that makes [Claude quick write](https://support.claude.com/en/articles/18981055-use-quick-write-in-claude-desktop) dictation usable in the terminal: hold Right Ctrl, speak, release, and the text is pasted at the prompt.

There is also a Python version for Linux with X11: see [Linux](#linux).

## Why

Quick write is a beta feature of Claude Desktop, launched on December 17, 2026. You hold a key, speak, and your words are typed at the cursor in almost any app.

Terminals are among the exceptions: the help page says that quick write won't type into them. When you dictate with a terminal in focus, the text is copied to the clipboard and a message tells you that you can paste it with Ctrl+V.

So the text is already there, and only the last keystroke is missing. This script adds it.

## Requirements

- Windows with Windows PowerShell 5.1, which is already included: there is nothing to install
- Claude Desktop 19.28495.0 or later, on a plan that includes quick write (Free, Pro, Max or Ultra at the time of writing)
- Quick write turned on: `Settings > Desktop app > Quick write > Dictate anywhere`
- The default dictation key, Right Ctrl
- A terminal that pastes with Ctrl+V

Tested on Windows 11 26H2 with Claude Desktop 19.39161.4 and Windows Terminal Canary 1.27, with a WSL shell.

## Usage

1. Download [`quick-write-terminal-paste.ps1`](quick-write-terminal-paste.ps1) and [`quick-write-terminal-paste.cmd`](quick-write-terminal-paste.cmd) into the same folder.
2. Double-click the `.cmd` file. It starts the script without a window, and an information icon appears in the system tray.
3. In the terminal, hold Right Ctrl, speak, and release.
4. Don't press other keys until the text appears.

Windows may warn you about downloaded files, and by default it does not run downloaded PowerShell scripts: the `.cmd` file uses `-ExecutionPolicy Bypass`, for this script only. Both files are short, so you can read them before running them.

To start it with Windows, press `Win+R`, open `shell:startup`, and put a shortcut to the `.cmd` file in that folder.

To stop it, right-click the tray icon and choose Exit.

## How it works

Every 50 ms the script checks whether Right Ctrl is held down in a terminal. Then it waits for new text on the clipboard and sends Ctrl+V only if:

- the text arrives within two and a half minutes (quick write stops listening after two)
- the same window is still active
- no other key has been pressed in the meantime

While quick write listens, it hides the key from Windows, so the script cannot tell when you release it. This is why it waits that long.

It never presses Enter, so you can read the text before running it. It does not store or send anything. The dictated text stays on the clipboard.

PowerShell does this by calling a few functions of the Windows API (`GetAsyncKeyState`, `GetForegroundWindow`, `GetClipboardSequenceNumber`, `keybd_event`) through `Add-Type`. While idle it uses about 95 MB of memory and 1% of one CPU core.

## Limitations

- It covers plain dictation only, not the "Write for me" requests (Right Ctrl + Right Shift, or Right Alt).
- It recognizes Windows Terminal and the classic console window. For other terminals, add their window class to `$TerminalClasses`.
- It does not work in terminals running as administrator, unless the script runs as administrator too.
- If you copy something with the mouse in the same terminal window while the script is waiting for the dictation, that text is pasted instead.
- If you changed the dictation key in Claude Desktop, change the `RightCtrl` key code in the script.
- Security software may flag a script that checks keys and pastes text, especially on managed computers.
- If quick write starts typing into terminals on its own, you no longer need this script.

## Linux

Quick write runs on Linux with X11 (Wayland isn't supported), and there too it won't type into terminals. [`quick-write-terminal-paste.py`](quick-write-terminal-paste.py) does the same job as the PowerShell script.

### Requirements

- An X11 session, as quick write requires
- Python 3 and the X11 libraries libX11, libXtst and libXfixes, which X11 desktops already include: there is nothing to install
- A terminal that pastes with Ctrl+Shift+V

Tested with Python 3.10 on Ubuntu 22.04, in a virtual X11 display (Xvfb) with a simulated dictation. Not yet tested with Claude Desktop itself: on the test account, Claude Desktop 19.39161.4 for Linux did not offer quick write yet. So it is not yet confirmed that on Linux, too, quick write leaves the text on the clipboard when a terminal is in focus.

### Usage

1. Download [`quick-write-terminal-paste.py`](quick-write-terminal-paste.py) into `~/.local/bin/`.
2. Run `python3 ~/.local/bin/quick-write-terminal-paste.py &`.
3. In the terminal, hold Right Ctrl, speak, and release.
4. Don't press other keys until the text appears.

To start it with your desktop, copy [`quick-write-terminal-paste.desktop`](quick-write-terminal-paste.desktop) into `~/.config/autostart/`.

To stop it, run `pkill -f quick-write-terminal-paste.py`. It has no tray icon.

### How it works

The logic is the same as on Windows, with the X11 equivalents of the Windows functions, called through `ctypes`:

- `XQueryKeymap` reads which keys are down, instead of `GetAsyncKeyState`
- `_NET_ACTIVE_WINDOW` and `WM_CLASS` tell whether the active window is a terminal, instead of `GetForegroundWindow` and `GetClassName`
- the XFIXES extension reports each new clipboard owner, instead of `GetClipboardSequenceNumber`
- the XTEST extension sends Ctrl+Shift+V, instead of `keybd_event` with Ctrl+V

While idle it uses about 14 MB of memory and a negligible share of one CPU core.

### Limitations

- The terminals it recognizes are listed in `TERMINAL_CLASSES`. For another terminal, run `xprop WM_CLASS`, click its window, and add the name.
- xterm and urxvt don't paste the clipboard with Ctrl+Shift+V by default: they need a key binding, or a change to `PASTE_KEYS`.
- It notices any new clipboard owner, without checking that it holds text.
- Under Wayland it can't work, like quick write.

This is an unofficial project, not affiliated with Anthropic.

## License

[MIT](LICENSE)
