# UE エディタのウィンドウを前面に出す（fps の測定用。裏にあるとエディタが 3fps に落とすため）
Add-Type @"
using System; using System.Runtime.InteropServices;
public class FocusW { [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern void keybd_event(byte v, byte s, uint f, UIntPtr e); }
"@
$p = Get-Process UnrealEditor | Where-Object { $_.MainWindowTitle -like "*Unreal Editor*" } | Select-Object -First 1
[FocusW]::keybd_event(0x12, 0, 0, [UIntPtr]::Zero)
[FocusW]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
[FocusW]::keybd_event(0x12, 0, 2, [UIntPtr]::Zero)
