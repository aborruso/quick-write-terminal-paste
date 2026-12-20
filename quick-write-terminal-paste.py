#!/usr/bin/env python3
# Claude quick write does not type into terminals: it leaves the text on the clipboard.
# If the dictation (holding Right Ctrl) starts from a terminal, this script pastes
# the text as soon as it reaches the clipboard, with Ctrl+Shift+V. It never presses Enter.
#
# Linux with X11 only, like quick write. It needs only Python 3 and the X11 libraries
# that every X11 desktop already has (libX11, libXtst, libXfixes): there is nothing to install.
# To stop it: pkill -f quick-write-terminal-paste.py

import ctypes
import ctypes.util
import os
import socket
import sys
import time

# WM_CLASS of the terminals, compared without case (run `xprop WM_CLASS` and click a window to see it)
TERMINAL_CLASSES = {
    'gnome-terminal-server', 'gnome-terminal', 'xfce4-terminal', 'konsole', 'mate-terminal',
    'lxterminal', 'qterminal', 'tilix', 'terminator', 'kitty', 'alacritty',
    'org.wezfurlong.wezterm', 'ghostty', 'com.mitchellh.ghostty', 'ptyxis', 'org.gnome.ptyxis',
}
PASTE_KEYS = ['Control_L', 'Shift_L', 'v']   # how Linux terminals paste the clipboard
DICTATION_KEY = 'Control_R'                 # the default quick write key
# The wait must cover the whole dictation, as in the Windows version
MAX_WAIT = 150.0   # s: quick write stops after two minutes, plus the time to clean up the text
MIN_HOLD = 0.25    # s: a shorter press is not a dictation
TICK = 0.05        # s

# Only one copy at a time, or the text would be pasted twice
lock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
try:
    lock.bind('\0quick-write-terminal-paste-%d' % os.getuid())
except OSError:
    sys.exit(0)


def load(name):
    path = ctypes.util.find_library(name)
    if not path:
        sys.exit('Library lib%s not found: this script needs an X11 session' % name)
    return ctypes.CDLL(path)


x11, xtst, xfixes = load('X11'), load('Xtst'), load('Xfixes')
c_window = ctypes.c_ulong
x11.XOpenDisplay.restype = ctypes.c_void_p
x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
x11.XDefaultRootWindow.restype = c_window
x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
x11.XInternAtom.restype = ctypes.c_ulong
x11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
x11.XStringToKeysym.restype = ctypes.c_ulong
x11.XStringToKeysym.argtypes = [ctypes.c_char_p]
x11.XKeysymToKeycode.restype = ctypes.c_ubyte
x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
x11.XQueryKeymap.argtypes = [ctypes.c_void_p, ctypes.c_char * 32]
x11.XGetWindowProperty.argtypes = [
    ctypes.c_void_p, c_window, ctypes.c_ulong, ctypes.c_long, ctypes.c_long, ctypes.c_int,
    ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int),
    ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
    ctypes.POINTER(ctypes.c_void_p)]
x11.XGetInputFocus.argtypes = [ctypes.c_void_p, ctypes.POINTER(c_window), ctypes.POINTER(ctypes.c_int)]
x11.XQueryTree.argtypes = [
    ctypes.c_void_p, c_window, ctypes.POINTER(c_window), ctypes.POINTER(c_window),
    ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint)]
x11.XFree.argtypes = [ctypes.c_void_p]
x11.XPending.argtypes = [ctypes.c_void_p]
x11.XNextEvent.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
x11.XFlush.argtypes = [ctypes.c_void_p]
xtst.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
xfixes.XFixesQueryExtension.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)]
xfixes.XFixesSelectSelectionInput.argtypes = [ctypes.c_void_p, c_window, ctypes.c_ulong, ctypes.c_ulong]


class ClassHint(ctypes.Structure):
    _fields_ = [('name', ctypes.c_void_p), ('cls', ctypes.c_void_p)]


x11.XGetClassHint.argtypes = [ctypes.c_void_p, c_window, ctypes.POINTER(ClassHint)]

# A window can close while it is being read: ignore X errors instead of exiting
ErrorHandler = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
ignore_errors = ErrorHandler(lambda display, error: 0)
x11.XSetErrorHandler(ignore_errors)

display = x11.XOpenDisplay(None)
if not display:
    sys.exit('Cannot open the X11 display: quick write, and this script, need X11 (not Wayland)')
root = x11.XDefaultRootWindow(display)
NET_ACTIVE_WINDOW = x11.XInternAtom(display, b'_NET_ACTIVE_WINDOW', False)
CLIPBOARD = x11.XInternAtom(display, b'CLIPBOARD', False)
XA_WINDOW = 33


def keycode(name):
    return x11.XKeysymToKeycode(display, x11.XStringToKeysym(name.encode()))


DICTATION = keycode(DICTATION_KEY)
IGNORED = {DICTATION, keycode('Control_L')}
PASTE = [keycode(name) for name in PASTE_KEYS]

# Count the changes of clipboard owner, like GetClipboardSequenceNumber on Windows
event_base, error_base = ctypes.c_int(), ctypes.c_int()
if not xfixes.XFixesQueryExtension(display, ctypes.byref(event_base), ctypes.byref(error_base)):
    sys.exit('The XFIXES extension is missing')
xfixes.XFixesSelectSelectionInput(display, root, CLIPBOARD, 1)   # 1 = SetSelectionOwnerNotifyMask
event = (ctypes.c_long * 24)()
clipboard_changes = 0


def read_clipboard_events():
    global clipboard_changes
    while x11.XPending(display):
        x11.XNextEvent(display, event)
        if ctypes.cast(event, ctypes.POINTER(ctypes.c_int))[0] == event_base.value:
            clipboard_changes += 1


def keys_down():
    keymap = (ctypes.c_char * 32)()
    x11.XQueryKeymap(display, keymap)
    return {byte * 8 + bit for byte, value in enumerate(keymap.raw) for bit in range(8) if value >> bit & 1}


def active_window():
    kind, size, count, rest = ctypes.c_ulong(), ctypes.c_int(), ctypes.c_ulong(), ctypes.c_ulong()
    data = ctypes.c_void_p()
    status = x11.XGetWindowProperty(display, root, NET_ACTIVE_WINDOW, 0, 1, False, XA_WINDOW,
                                    ctypes.byref(kind), ctypes.byref(size), ctypes.byref(count),
                                    ctypes.byref(rest), ctypes.byref(data))
    window = 0
    if status == 0 and data.value:
        if count.value:
            window = ctypes.cast(data, ctypes.POINTER(ctypes.c_ulong))[0]
        x11.XFree(data)
    if not window:   # no window manager hint: use the keyboard focus
        focus, revert = c_window(), ctypes.c_int()
        x11.XGetInputFocus(display, ctypes.byref(focus), ctypes.byref(revert))
        window = focus.value
    return window


def class_of(window):
    # The focus can be a child of the window that has WM_CLASS: walk up to find it
    for _ in range(10):
        if window in (0, 1, root):
            return set()
        hint = ClassHint()
        if x11.XGetClassHint(display, window, ctypes.byref(hint)):
            names = set()
            for pointer in (hint.name, hint.cls):
                if pointer:
                    names.add(ctypes.string_at(pointer).decode(errors='replace').lower())
                    x11.XFree(pointer)
            return names
        parent, root_out, children, count = c_window(), c_window(), ctypes.c_void_p(), ctypes.c_uint()
        if not x11.XQueryTree(display, window, ctypes.byref(root_out), ctypes.byref(parent),
                              ctypes.byref(children), ctypes.byref(count)):
            return set()
        if children.value:
            x11.XFree(children)
        window = parent.value
    return set()


def is_terminal(window):
    return bool(class_of(window) & TERMINAL_CLASSES)


def paste():
    for code in PASTE:
        xtst.XTestFakeKeyEvent(display, code, True, 0)
    for code in reversed(PASTE):
        xtst.XTestFakeKeyEvent(display, code, False, 0)
    x11.XFlush(display)


already_down = set()


def other_key_down(keys):
    # X11 can report a key as stuck down: only keys pressed after the dictation starts count
    already_down.intersection_update(keys)
    return any(key not in already_down and key not in IGNORED for key in keys)


state = dict(waiting=False, held=False, cancelled=False, window=0, clipboard=0, first=0.0, last=0.0)


def watch_dictation():
    read_clipboard_events()
    keys = keys_down()
    down = DICTATION in keys
    if not down and not state['waiting']:   # idle
        state['held'] = False
        return

    now = time.monotonic()
    window = active_window()
    if down:
        if not state['held']:
            state.update(held=True, cancelled=not is_terminal(window), window=window, first=now)
            already_down.clear()
            already_down.update(keys)
        # Another key, as in Ctrl+C, or another window: not a dictation
        if window != state['window'] or other_key_down(keys):
            state['cancelled'] = True
        state.update(waiting=not state['cancelled'], clipboard=clipboard_changes, last=now)
        if now - state['first'] < MIN_HOLD:
            state['waiting'] = False
        return

    state['held'] = False
    if now - state['last'] > MAX_WAIT or window != state['window'] or other_key_down(keys):
        state['waiting'] = False
    elif clipboard_changes != state['clipboard']:
        state['waiting'] = False
        paste()


try:
    while True:
        watch_dictation()
        time.sleep(TICK)
except KeyboardInterrupt:
    pass
