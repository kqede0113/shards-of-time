# 単体起動のゲームのウィンドウを前に出し、本物の入力（左クリック / キー）を送る（入力の確かめ用）
# 使い方: powershell -File tools/unreal/send_input.ps1 click   または  key Q   または  key Escape
param([string]$kind, [string]$key = "")
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(int f, int x, int y, int d, int e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte v, byte s, int f, int e);
  public struct RECT { public int L, T, R, B; }
}
"@
$p = Get-Process UnrealEditor | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
[W]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
Start-Sleep -Milliseconds 400
$r = New-Object W+RECT
[W]::GetWindowRect($p.MainWindowHandle, [ref]$r) | Out-Null
[W]::SetCursorPos([int](($r.L + $r.R) / 2), [int](($r.T + $r.B) / 2)) | Out-Null
Start-Sleep -Milliseconds 200
if ($kind -eq "click") { [W]::mouse_event(2, 0, 0, 0, 0); Start-Sleep -Milliseconds 80; [W]::mouse_event(4, 0, 0, 0, 0) }
else { if ($key -eq "Escape") { $v = [byte]0x1B } else { $v = [byte][char]$key.ToUpper() }; [W]::keybd_event($v, 0, 0, 0); Start-Sleep -Milliseconds 80; [W]::keybd_event($v, 0, 2, 0) }
"sent $kind $key to $($p.MainWindowTitle)"
