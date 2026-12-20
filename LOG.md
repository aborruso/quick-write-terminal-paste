# Log

## 2026-12-20

- Linux version for X11 (`quick-write-terminal-paste.py`), with the same logic: Python 3 and the X11 libraries only, nothing to install; tested in Xvfb with a simulated dictation, not yet with Claude Desktop

## 2026-12-19

- Fix: dictations longer than about 10 seconds were not pasted, because quick write hides the key while it listens and the wait started too early
- First release: pastes quick write dictation into Windows Terminal and the classic console, with nothing to install
- Windows can report a key as stuck down: only keys pressed after the dictation starts cancel the paste
