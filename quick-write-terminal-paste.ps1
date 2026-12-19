# Claude quick write does not type into terminals: it leaves the text on the clipboard.
# If the dictation (holding Right Ctrl) starts from a terminal, this script pastes
# the text as soon as it reaches the clipboard. It never presses Enter.
#
# It only needs what Windows already includes (Windows PowerShell 5.1).
# To stop it, right-click its icon in the system tray and choose Exit.

$TerminalClasses = 'CASCADIA_HOSTING_WINDOW_CLASS', 'ConsoleWindowClass'   # Windows Terminal, classic console
# While it listens, quick write hides the key from Windows: after about half a second Right Ctrl
# looks released, even if it is still held. So the wait must cover the whole dictation.
$MaxWait = 150000   # ms: quick write stops after two minutes, plus the time to clean up the text
$MinHold = 250      # ms: a shorter press is not a dictation

Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -Namespace QuickWrite -Name Native -MemberDefinition @'
[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
[DllImport("user32.dll")] public static extern uint GetClipboardSequenceNumber();
[DllImport("user32.dll")] public static extern bool IsClipboardFormatAvailable(uint format);
[DllImport("user32.dll")] static extern short GetAsyncKeyState(int key);
[DllImport("user32.dll")] static extern void keybd_event(byte key, byte scan, uint flags, UIntPtr extra);
[DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr window, System.Text.StringBuilder name, int size);

const int Ctrl = 0x11, RightCtrl = 0xA3, V = 0x56;
const uint KeyUp = 2;

public static bool RightCtrlDown() { return (GetAsyncKeyState(RightCtrl) & 0x8000) != 0; }

static bool[] alreadyDown = new bool[256];

// Windows can report a key as stuck down: only keys pressed after this call count
public static void RememberKeys()
{
    for (int key = 0x08; key < 0xFF; key++) alreadyDown[key] = (GetAsyncKeyState(key) & 0x8000) != 0;
}

// Keys from Backspace on: mouse buttons are not considered
public static bool OtherKeyDown()
{
    for (int key = 0x08; key < 0xFF; key++)
    {
        bool down = (GetAsyncKeyState(key) & 0x8000) != 0;
        if (!down) alreadyDown[key] = false;
        else if (!alreadyDown[key] && key != Ctrl && key != RightCtrl) return true;
    }
    return false;
}

public static string ClassOf(IntPtr window)
{
    var name = new System.Text.StringBuilder(256);
    GetClassName(window, name, name.Capacity);
    return name.ToString();
}

public static void Paste()
{
    keybd_event(Ctrl, 0, 0, UIntPtr.Zero);
    keybd_event(V, 0, 0, UIntPtr.Zero);
    keybd_event(V, 0, KeyUp, UIntPtr.Zero);
    keybd_event(Ctrl, 0, KeyUp, UIntPtr.Zero);
}
'@

# Only one copy at a time, or the text would be pasted twice
$isFirst = $false
$mutex = New-Object System.Threading.Mutex($true, 'QuickWriteTerminalPaste', [ref]$isFirst)
if (-not $isFirst) { exit }

$state = @{ Waiting = $false; Held = $false; Cancelled = $false; Window = [IntPtr]::Zero; Clipboard = 0; FirstPress = 0; LastPress = 0 }
$clock = [System.Diagnostics.Stopwatch]::StartNew()

function Watch-Dictation {
    $down = [QuickWrite.Native]::RightCtrlDown()
    if (-not $down -and -not $state.Waiting) { $state.Held = $false; return }   # idle

    $window = [QuickWrite.Native]::GetForegroundWindow()
    if ($down) {
        if (-not $state.Held) {
            $state.Held = $true
            $state.Cancelled = [QuickWrite.Native]::ClassOf($window) -notin $TerminalClasses
            $state.Window = $window
            $state.FirstPress = $clock.ElapsedMilliseconds
            [QuickWrite.Native]::RememberKeys()
        }
        # Another key, as in Ctrl+C, or another window: not a dictation
        if ($window -ne $state.Window -or [QuickWrite.Native]::OtherKeyDown()) { $state.Cancelled = $true }
        $state.Waiting = -not $state.Cancelled
        $state.Clipboard = [QuickWrite.Native]::GetClipboardSequenceNumber()
        $state.LastPress = $clock.ElapsedMilliseconds
        if ($state.LastPress - $state.FirstPress -lt $MinHold) { $state.Waiting = $false }
        return
    }

    $state.Held = $false
    $elapsed = $clock.ElapsedMilliseconds - $state.LastPress
    if ($elapsed -gt $MaxWait -or $window -ne $state.Window -or [QuickWrite.Native]::OtherKeyDown()) {
        $state.Waiting = $false
    }
    elseif ([QuickWrite.Native]::GetClipboardSequenceNumber() -ne $state.Clipboard -and
            [QuickWrite.Native]::IsClipboardFormatAvailable(13)) {   # 13 = Unicode text
        $state.Waiting = $false
        [QuickWrite.Native]::Paste()
    }
}

$icon = New-Object System.Windows.Forms.NotifyIcon
$icon.Icon = [System.Drawing.SystemIcons]::Information
$icon.Text = 'Quick write terminal paste'
$icon.ContextMenuStrip = New-Object System.Windows.Forms.ContextMenuStrip
$null = $icon.ContextMenuStrip.Items.Add('Exit', $null, { [System.Windows.Forms.Application]::Exit() })
$icon.Visible = $true

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 50
$timer.Add_Tick({ Watch-Dictation })
$timer.Start()

try { [System.Windows.Forms.Application]::Run() }
finally {
    $timer.Dispose()
    $icon.Dispose()
    $mutex.Dispose()
}
