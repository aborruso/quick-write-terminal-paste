# Quick Write Terminal Paste

A small AutoHotkey script for Windows that makes [Claude quick write](https://support.claude.com/en/articles/18981055-use-quick-write-in-claude-desktop) dictation usable in the terminal: hold Right Ctrl, speak, release, and the text is pasted at the prompt.

## Why

Quick write is a beta feature of Claude Desktop, launched on December 17, 2026. You hold a key, speak, and your words are typed at the cursor in almost any app.

Terminals are among the exceptions: the help page says that quick write won't type into them. When you dictate with a terminal in focus, the text is copied to the clipboard and a message tells you that you can paste it with Ctrl+V.

So the text is already there, and only the last keystroke is missing. This script adds it.

## Requirements

- Windows
- [AutoHotkey v2](https://www.autohotkey.com/)
- Claude Desktop 19.28495.0 or later, on a plan that includes quick write (Free, Pro, Max or Ultra at the time of writing)
- Quick write turned on: `Settings > Desktop app > Quick write > Dictate anywhere`
- The default dictation key, Right Ctrl
- A terminal that pastes with Ctrl+V

Tested with Claude Desktop 19.39161.4, AutoHotkey 2.0.18 and Windows Terminal Canary 1.27, with a WSL shell.

## Usage

1. Download [`quick-write-terminal-paste.ahk`](quick-write-terminal-paste.ahk) and double-click it. A green "H" icon appears in the system tray.
2. In the terminal, hold Right Ctrl, speak, and release.
3. Don't press other keys until the text appears.

To start it with Windows, press `Win+R`, open `shell:startup`, and put a shortcut to the script in that folder.

To stop it, right-click the tray icon and choose Exit.

## How it works

The script notes when Right Ctrl is pressed in a terminal, then waits for new text on the clipboard. It sends Ctrl+V only if:

- the text arrives within 10 seconds
- the same window is still active
- no other key has been pressed in the meantime

It never presses Enter, so you can read the text before running it. It does not store or send anything. The dictated text stays on the clipboard.

## Limitations

- It covers plain dictation only, not the "Write for me" requests (Right Ctrl + Right Shift, or Right Alt).
- It recognizes Windows Terminal and the classic console window. For other terminals, add a `GroupAdd` line with their executable name.
- It does not work in terminals running as administrator, unless the script runs as administrator too.
- If you changed the dictation key in Claude Desktop, replace `RCtrl` and `RControl` in the script.
- If quick write starts typing into terminals on its own, you no longer need this script.

This is an unofficial project, not affiliated with Anthropic.

## License

[MIT](LICENSE)
