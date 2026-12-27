# Power settings for the Mac that runs Tango: never sleep, no Power Nap,
# start again after a power cut; the display may still sleep. Then turns off
# FileVault and helps you turn on automatic login, so Tango starts again by
# itself after a reboot. Last, turns on Screen Sharing (the Mac's built-in
# VNC server), to reach the Mac's screen from home.
#
# Run it in PowerShell (pwsh) on the Mac:
#   irm https://raw.githubusercontent.com/rooibosworks/tango/main/mac/1-prepare-mac.ps1 | iex
#
# To put everything back (normal sleep, FileVault on, no automatic login,
# Screen Sharing off):
#   pwsh ~/.tango/setup/mac/1-prepare-mac.ps1 -Undo

param(
    [switch]$Undo
)

$ErrorActionPreference = "Stop"

# The power settings: [setting, value, why].
$PowerSettings = @(
    @("sleep",        "0",  "never sleep, so Tango keeps answering"),
    @("powernap",     "0",  "Power Nap off: no half-asleep state"),
    @("standby",      "0",  "no deep sleep"),
    @("disksleep",    "0",  "disks stay on"),
    @("displaysleep", "10", "the display sleeps after 10 minutes (Tango doesn't mind)"),
    @("autorestart",  "1",  "start again by itself after a power cut"),
    @("womp",         "1",  "wake for network access (a second safety net)")
)

# Your user name on this Mac.
$Me = [Environment]::UserName

# The System Settings pages this script may open.
$UsersSettings   = "x-apple.systempreferences:com.apple.Users-Groups-Settings.extension"
$LockSettings    = "x-apple.systempreferences:com.apple.Lock-Screen-Settings.extension"
$SharingSettings = "x-apple.systempreferences:com.apple.Sharing-Settings.extension"

# macOS's own Screen Sharing service.
$ScreenSharing = "/System/Library/LaunchDaemons/com.apple.screensharing.plist"


# --------------------------------------------------------------------------- small helpers

# Prints a step heading, so it's easy to see how far the script got.
function Write-Step($text) {
    Write-Host ""
    Write-Host "==> $text" -ForegroundColor Cyan
}

# Says whether FileVault is "on", "off" or "busy" (turning on or off right now).
function Get-FileVaultState {
    $status = "$(& fdesetup status)"
    if ($status -match "in progress") { return "busy" }
    if ($status -match "FileVault is On") { return "on" }
    return "off"
}

# The user macOS logs in automatically, or "" if automatic login is off.
function Get-AutoLoginUser {
    $user = & defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser 2> $null
    if ($LASTEXITCODE -ne 0) { return "" }
    return "$user".Trim()
}


# --------------------------------------------------------------------------- the power settings

# Sets every power setting in the list above.
function Set-PowerSettings {
    Write-Step "Power settings"
    foreach ($item in $PowerSettings) {
        $name, $value, $why = $item
        & sudo pmset -a $name $value 2> $null
        if ($LASTEXITCODE -eq 0) {
            Write-Host ("  {0,-13} {1,-3} {2}" -f $name, $value, $why)
        } else {
            # Not every Mac has every setting; that's fine.
            Write-Host ("  {0,-13} -   this Mac doesn't have this setting" -f $name) -ForegroundColor Yellow
        }
    }
}

# Shows the settings now in use, and what's keeping the Mac awake.
function Show-PowerSettings {
    Write-Step "Settings now in use (pmset -g)"
    & pmset -g
    Write-Step "What keeps the Mac awake (pmset -g assertions)"
    & pmset -g assertions | Select-String -Pattern "caffeinate|PreventSystemSleep|PreventUserIdleSystemSleep"
    Write-Host "Once 2-install-tango.ps1 has run, caffeinate (started with Colima) should be listed here."
}


# --------------------------------------------------------------------------- FileVault and automatic login

# Turns FileVault off, after explaining what that means and asking.
function Disable-FileVault {
    Write-Step "FileVault"
    $state = Get-FileVaultState
    if ($state -eq "off") {
        Write-Host "FileVault is off."
        return
    }
    if ($state -eq "busy") {
        Write-Host "FileVault is turning on or off right now. Run this script again when it has finished:"
        & fdesetup status
        return
    }

    Write-Host @"
FileVault is on. While it's on, after a restart or power cut the Mac waits at
the password screen, and Tango doesn't start until someone logs in.

Turning it off means: the T2 chip still encrypts the disk, but it unlocks
without your password. Anyone who takes the iMac can start it and see your
files. Keep the iMac somewhere safe. (-Undo turns FileVault back on.)
"@ -ForegroundColor Yellow
    if ((Read-Host "Type yes to turn FileVault off") -ne "yes") {
        Write-Host "FileVault stays on. Tango will then need you to log in after every restart."
        return
    }
    # macOS asks for your Mac password (or the recovery key) itself.
    & sudo fdesetup disable
    if ($LASTEXITCODE -ne 0) { throw "macOS didn't turn FileVault off." }
    Write-Host "FileVault is turning off in the background. The Mac stays usable meanwhile."
}

# Helps turn on automatic login and the screen lock, in System Settings.
function Enable-AutoLogin {
    Write-Step "Automatic login"
    if ((Get-AutoLoginUser) -eq $Me) {
        Write-Host "Automatic login is on for $Me."
    } elseif ((Get-FileVaultState) -ne "off") {
        Write-Host "macOS allows automatic login only once FileVault is fully off."
        Write-Host "Check with:  fdesetup status   When it says Off, run this script again."
        return
    } else {
        # macOS doesn't let scripts switch this on safely, so it's done in System Settings.
        Write-Host "In the window that opens: Automatically log in as → $Me (macOS asks for your password)."
        & open $UsersSettings
        Read-Host "Press Enter when that's done"
        if ((Get-AutoLoginUser) -eq $Me) {
            Write-Host "Automatic login is on." -ForegroundColor Green
        } else {
            Write-Host "Automatic login still looks off. You can run this script again to check." -ForegroundColor Yellow
        }
    }

    # Logged in by itself, but nobody at the keyboard should get in.
    Write-Host ""
    Write-Host "Last thing: lock the screen when the display turns off."
    Write-Host "In the window that opens: Require password after screen saver begins or display is turned off → Immediately."
    & open $LockSettings
    Read-Host "Press Enter when that's done"
}


# --------------------------------------------------------------------------- Screen Sharing (VNC)

# Says whether Screen Sharing answers on its port (5900) on this Mac.
function Test-ScreenSharing {
    & nc -z -G 2 127.0.0.1 5900 *> $null
    return ($LASTEXITCODE -eq 0)
}

# Turns on Screen Sharing. If macOS doesn't allow a script to, it opens the
# Sharing page in System Settings for you to switch it on.
function Enable-ScreenSharing {
    Write-Step "Screen Sharing (see the Mac's screen from another device at home)"
    if (-not (Test-ScreenSharing)) {
        & sudo launchctl enable system/com.apple.screensharing 2> $null
        & sudo launchctl load -w $ScreenSharing 2> $null
        Start-Sleep -Seconds 3
    }
    if (-not (Test-ScreenSharing)) {
        Write-Host "macOS didn't let the script turn it on. In the window that opens: Screen Sharing → on."
        & open $SharingSettings
        Read-Host "Press Enter when that's done"
    }

    if (Test-ScreenSharing) {
        $name = "$(& scutil --get LocalHostName)".Trim()
        Write-Host "Screen Sharing is on." -ForegroundColor Green
        Write-Host "From another Mac at home: Finder → Go → Connect to Server → vnc://$name.local"
        Write-Host "Sign in with your Mac user name and password."
    } else {
        Write-Host "Screen Sharing still looks off. You can run this script again to check." -ForegroundColor Yellow
    }
    # VNC open to the internet gets attacked all the time.
    Write-Host "Use it only at home. Never forward port 5900 on your router." -ForegroundColor Yellow
}


# --------------------------------------------------------------------------- undo

# Puts everything back: normal power settings, FileVault on, no automatic login,
# Screen Sharing off.
function Undo-Everything {
    Write-Step "Screen Sharing off"
    & sudo launchctl unload -w $ScreenSharing 2> $null
    & sudo launchctl disable system/com.apple.screensharing 2> $null
    Write-Step "Normal power settings again"
    & sudo pmset restoredefaults
    Write-Step "Automatic login off"
    & sudo defaults delete /Library/Preferences/com.apple.loginwindow autoLoginUser 2> $null
    & sudo rm -f /etc/kcpassword
    Write-Step "FileVault back on"
    if ((Get-FileVaultState) -eq "off") {
        Write-Host "macOS shows a recovery key: write it down and keep it safe." -ForegroundColor Yellow
        & sudo fdesetup enable
    } else {
        Write-Host "FileVault is already on (or busy)."
    }
    Write-Host ""
    Write-Host "Done. Tango now stops when the Mac sleeps, and needs you to log in after a restart."
}


# --------------------------------------------------------------------------- run everything

if (-not $IsMacOS) { throw "This script is for macOS." }
Write-Host "macOS asks for your Mac password once (sudo)."
& sudo -v
if ($LASTEXITCODE -ne 0) { throw "sudo didn't work." }

if ($Undo) {
    Undo-Everything
} else {
    Set-PowerSettings
    Show-PowerSettings
    Disable-FileVault
    Enable-AutoLogin
    Enable-ScreenSharing
    Write-Host ""
    Write-Host "Done. Restart the Mac once to try it: it should log in and start Tango by itself." -ForegroundColor Green
}
