# UE エディタのウィンドウを前面に出して、画面ごと PNG に撮る（ビューポートの警告の文字も写る。r14 の Data Layer の確かめ用）
param([string]$Out)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class CapW { [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern void keybd_event(byte v, byte s, uint f, UIntPtr e);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r); public struct RECT { public int L, T, R, B; } }
"@
$p = Get-Process UnrealEditor | Where-Object { $_.MainWindowTitle -like "*Unreal Editor*" } | Select-Object -First 1
[CapW]::keybd_event(0x12, 0, 0, [UIntPtr]::Zero); [CapW]::SetForegroundWindow($p.MainWindowHandle) | Out-Null; [CapW]::keybd_event(0x12, 0, 2, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 1500
$r = New-Object CapW+RECT; [CapW]::GetWindowRect($p.MainWindowHandle, [ref]$r) | Out-Null
$w = $r.R - $r.L; $h = $r.B - $r.T
$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
