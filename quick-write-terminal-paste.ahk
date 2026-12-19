#Requires AutoHotkey v2.0
#SingleInstance Force
InstallKeybdHook
A_MaxHotkeysPerInterval := 200   ; while held down, Right Ctrl repeats ~30 times per second

; Claude quick write does not type into terminals: it leaves the text on the clipboard.
; If the dictation (holding Right Ctrl) starts from a terminal, this script pastes
; the text as soon as it reaches the clipboard. It never presses Enter.

GroupAdd "Terminals", "ahk_exe WindowsTerminal.exe"
GroupAdd "Terminals", "ahk_class ConsoleWindowClass"

MAX_WAIT := 10000   ; ms: how long to wait for the text after the key is released

dictationWindow := 0
lastPress := 0

OnClipboardChange PasteDictation

; Fires on every key repeat: the last one roughly matches the release
#HotIf WinActive("ahk_group Terminals")
~RCtrl::
{
    global dictationWindow, lastPress
    dictationWindow := WinActive("A")
    lastPress := A_TickCount
}
#HotIf

PasteDictation(dataType) {
    global lastPress
    if (dataType != 1 || !lastPress)
        return
    elapsed := A_TickCount - lastPress
    lastPress := 0
    ; Only if the same window is still active and no other key has been pressed
    if (elapsed <= MAX_WAIT && WinActive("A") = dictationWindow && A_PriorKey = "RControl")
        Send "^v"
}
