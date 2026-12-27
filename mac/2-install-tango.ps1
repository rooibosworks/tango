# Sets up Tango on this Mac: Colima (a small Linux VM with Incus), the Tango
# container, the Cloudflare tunnel and the email-code sign-in.
#
# Run it in PowerShell (pwsh) on the Mac:
#   irm https://raw.githubusercontent.com/rooibosworks/tango/main/mac/2-install-tango.ps1 | iex
#
# Safe to run again: it only changes what's missing or different. Run it again
# to update Colima, Lima, Incus and Terraform, or after changing anything in terraform/.
#
# Where those programs come from:
#   - an Apple silicon Mac with Homebrew: Homebrew
#   - an Intel Mac, or a Mac without Homebrew: the makers' own downloads (GitHub and
#     HashiCorp), put in /usr/local/bin. Homebrew has no ready-made Intel versions
#     any more, so it would try to build them from source.
# Run mac/0-install-tools.sh first (git and PowerShell).
#
# Options (use the installed copy in ~/.tango/setup to pass them):
#   pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/tango-export-2026-12-24
#       also loads the data exported from Azure (dev/scripts/export_azure.py)
#   pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/Downloads/tango-phone-backup.json
#       or the phone backup (dev/scripts/phone-backup.js): it's turned into the
#       same kind of folder first (dev/scripts/phone_backup_to_export.py)
#   pwsh ~/.tango/setup/mac/2-install-tango.ps1 -ChangeSettings
#       asks all the questions again (domain, emails, tokens)
#   pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Update
#       only gets the newest version of these scripts; Tango itself isn't touched
#
# Settings are kept in ~/.tango/settings.json, tokens in the macOS Keychain,
# and Terraform's state in ~/.tango/. Nothing private goes into the repo.

param(
    [string]$Import = "",
    [switch]$ChangeSettings,
    [switch]$Update
)

$ErrorActionPreference = "Stop"

# Where things live.
$RepoUrl      = "https://github.com/rooibosworks/tango.git"
$TangoDir     = Join-Path $HOME ".tango"
$SetupDir     = Join-Path $TangoDir "setup"         # the installed copy of the setup files
$SettingsFile = Join-Path $TangoDir "settings.json"
$AgentLabel   = "com.komorebidev.tango.colima"
$AgentFile    = Join-Path $HOME "Library/LaunchAgents/$AgentLabel.plist"
$ToolBin      = "/usr/local/bin"                    # where the makers' downloads go
$ToolsFile    = Join-Path $TangoDir "tools.json"    # which version of each download is there
$UseHomebrew  = $false                              # decided in Test-ThisMac

# Size of the Colima VM (the iMac has 8 GB; macOS keeps the rest).
$VmCpus     = 2
$VmMemoryGb = 2
$VmDiskGb   = 30


# --------------------------------------------------------------------------- small helpers

# Prints a step heading, so it's easy to see how far the script got.
function Write-Step($text) {
    Write-Host ""
    Write-Host "==> $text" -ForegroundColor Cyan
}

# Runs a command and stops the script if it fails.
# Example: Invoke-Checked git clone <address> <folder>
# (Plain $args on purpose: options like -U are passed on to the command as they are.)
# Write "--" in quotes (incus exec tango "--" bash): PowerShell drops a bare -- before
# it reaches this function or Test-Command, and incus then reads the command's options.
function Invoke-Checked {
    $exe = $args[0]
    $rest = @($args | Select-Object -Skip 1)
    & $exe @rest
    if ($LASTEXITCODE -ne 0) {
        throw "This command failed: $($args -join ' ')"
    }
}

# Runs a command quietly and says whether it worked (true or false).
function Test-Command {
    $exe = $args[0]
    $rest = @($args | Select-Object -Skip 1)
    & $exe @rest *> $null
    return ($LASTEXITCODE -eq 0)
}

# Reads a token from the macOS Keychain ("" if it isn't there).
function Get-KeychainSecret($name) {
    $value = & security find-generic-password -a ([Environment]::UserName) -s "tango-$name" -w 2> $null
    if ($LASTEXITCODE -ne 0) { return "" }
    return "$value".Trim()
}

# Saves a token in the macOS Keychain (replaces an older one).
function Set-KeychainSecret($name, $value) {
    Invoke-Checked security add-generic-password -U -a ([Environment]::UserName) -s "tango-$name" -w $value
}

# Asks a question, showing the current answer; Enter keeps it.
function Read-Answer($question, $current) {
    $shown = if ($current) { " [$current]" } else { "" }
    $answer = Read-Host "$question$shown"
    if ([string]::IsNullOrWhiteSpace($answer)) { return $current }
    return $answer.Trim()
}


# --------------------------------------------------------------------------- 1. this Mac

# Checks this is a Mac, and decides where the programs come from: Homebrew on an
# Apple silicon Mac that has it, the makers' own downloads otherwise.
function Test-ThisMac {
    Write-Step "Checking this Mac"
    if (-not $IsMacOS) { throw "This script is for macOS." }
    $chip = (& uname -m).Trim()
    Write-Host "Chip: $chip (x86_64 = Intel, arm64 = Apple silicon)"
    foreach ($program in @("git", "curl")) {
        if (-not (Get-Command $program -ErrorAction SilentlyContinue)) {
            throw "$program is missing. Run mac/0-install-tools.sh first."
        }
    }

    # Homebrew lives in /opt/homebrew on Apple silicon.
    $script:UseHomebrew = ($chip -eq "arm64") -and (Test-Path "/opt/homebrew/bin/brew")
    if ($script:UseHomebrew) {
        if ($env:PATH -notlike "*/opt/homebrew/bin*") { $env:PATH = "/opt/homebrew/bin:" + $env:PATH }
        Write-Host "Using Homebrew."
    } else {
        if ($env:PATH -notlike "*$ToolBin*") { $env:PATH = "$($ToolBin):" + $env:PATH }
        Write-Host "Using the makers' own downloads (no Homebrew)."
    }
}


# --------------------------------------------------------------------------- 2. programs

# Installs Colima, Lima, Incus (the command) and Terraform, or updates them.
function Install-Programs {
    if ($UseHomebrew) { Install-WithHomebrew } else { Install-FromMakers }
    foreach ($program in @("colima", "limactl", "incus", "terraform", "git")) {
        if (-not (Get-Command $program -ErrorAction SilentlyContinue)) {
            throw "$program is still missing after installing."
        }
    }
}

# Homebrew's way (Apple silicon). Colima brings Lima with it.
function Install-WithHomebrew {
    Write-Step "Installing Colima, Incus and Terraform with Homebrew"
    $brewBin = Split-Path (Get-Command brew).Source

    # Terraform comes from HashiCorp's own Homebrew "tap".
    if ((& brew tap) -notcontains "hashicorp/tap") {
        Invoke-Checked brew tap hashicorp/tap
    }
    foreach ($formula in @("colima", "incus", "hashicorp/tap/terraform")) {
        $short = $formula.Split("/")[-1]
        if (Test-Path "$brewBin/$short") {
            # Already there: update it if Homebrew has a newer version.
            & brew upgrade $formula *> $null
        } else {
            Invoke-Checked brew install $formula
        }
    }
}

# The newest release of a project on GitHub: its version, and the address of the
# file whose name matches $pattern (for example colima-Darwin-x86_64).
function Get-GitHubDownload($project, $pattern) {
    $release = Invoke-RestMethod "https://api.github.com/repos/$project/releases/latest"
    $file = $release.assets | Where-Object { $_.name -match $pattern } | Select-Object -First 1
    if (-not $file) {
        throw "Couldn't find a file like $pattern in $project's newest release. Ask Claude, with this message."
    }
    return @{ version = $release.tag_name; url = $file.browser_download_url }
}

# The newest Terraform, from HashiCorp's own download site.
function Get-TerraformDownload($arch) {
    $release = Invoke-RestMethod "https://api.releases.hashicorp.com/v1/releases/terraform/latest"
    $build = $release.builds | Where-Object { $_.os -eq "darwin" -and $_.arch -eq $arch } | Select-Object -First 1
    if (-not $build) { throw "Couldn't find Terraform for macOS ($arch). Ask Claude, with this message." }
    return @{ version = $release.version; url = $build.url }
}

# The makers' own downloads (Intel Macs, or no Homebrew), into /usr/local/bin.
# Each one is downloaded again only when there is a newer version.
function Install-FromMakers {
    Write-Step "Installing Colima, Lima, Incus and Terraform from their makers"
    # Each maker spells the chip its own way.
    if ((& uname -m).Trim() -eq "x86_64") {
        $chip = @{ mac = "x86_64"; incus = "x86_64"; terraform = "amd64" }
    } else {
        $chip = @{ mac = "arm64"; incus = "aarch64"; terraform = "arm64" }
    }
    $downloads = [ordered]@{
        colima    = Get-GitHubDownload "abiosoft/colima" "^colima-Darwin-$($chip.mac)$"
        lima      = Get-GitHubDownload "lima-vm/lima" "^lima-[0-9.]+-Darwin-$($chip.mac)\.tar\.gz$"
        incus     = Get-GitHubDownload "lxc/incus" "^bin\.macos\.incus\.$($chip.incus)$"
        terraform = Get-TerraformDownload $chip.terraform
    }
    # The command each download gives (Lima's is limactl).
    $command = @{ colima = "colima"; lima = "limactl"; incus = "incus"; terraform = "terraform" }

    # Which versions are there already (from the last run).
    $installed = @{}
    if (Test-Path $ToolsFile) {
        (Get-Content $ToolsFile -Raw | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $installed[$_.Name] = $_.Value }
    }

    $work = Join-Path ([IO.Path]::GetTempPath()) "tango-downloads"
    New-Item -ItemType Directory -Force -Path $work | Out-Null
    Write-Host "Your Mac password may be asked (to write to $ToolBin); nothing shows while you type it."
    Invoke-Checked sudo mkdir -p $ToolBin

    foreach ($name in $downloads.Keys) {
        $download = $downloads[$name]
        if (($installed[$name] -eq $download.version) -and (Test-Path "$ToolBin/$($command[$name])")) {
            Write-Host "$name $($download.version) is already there."
            continue
        }
        Write-Host "Downloading $name $($download.version)"
        $file = Join-Path $work $name
        Invoke-WebRequest -Uri $download.url -OutFile $file
        if ($name -eq "lima") {
            # Lima comes as a folder (bin/, libexec/ and share/) that goes into /usr/local.
            # Unpacked here first: unpacking straight into /usr/local fails, because the
            # archive's "./" entry makes tar try to change /usr/local itself (protected).
            $folder = Join-Path $work "lima-folder"
            New-Item -ItemType Directory -Force -Path $folder | Out-Null
            Invoke-Checked tar -xzf $file -C $folder
            $usrLocal = Split-Path $ToolBin
            foreach ($part in @("bin", "libexec", "share")) {
                if (Test-Path (Join-Path $folder $part)) {
                    Invoke-Checked sudo mkdir -p "$usrLocal/$part"
                    # The / at the end copies what's inside the folder into the folder there.
                    Invoke-Checked sudo cp -R "$folder/$part/" "$usrLocal/$part/"
                }
            }
        } elseif ($name -eq "terraform") {
            # Terraform comes zipped.
            Invoke-Checked unzip -o -q $file -d "$work/terraform-zip"
            Invoke-Checked sudo install -m 755 "$work/terraform-zip/terraform" "$ToolBin/terraform"
        } else {
            # Colima and Incus are single programs.
            Invoke-Checked sudo install -m 755 $file "$ToolBin/$($command[$name])"
        }
        $installed[$name] = $download.version
        $installed | ConvertTo-Json | Set-Content $ToolsFile
    }
    Remove-Item -Recurse -Force $work
}


# --------------------------------------------------------------------------- 3. settings and tokens

# Loads the settings and tokens, asking for anything missing.
function Get-Settings {
    Write-Step "Settings"
    New-Item -ItemType Directory -Force -Path $TangoDir | Out-Null

    $s = [ordered]@{
        cloudflare_account_id = ""
        domain                = ""
        subdomain             = "tango"
        owner_email           = ""
        allowed_emails        = @()
        open_signup           = $false
        backup_repo           = ""
        healthcheck_url       = ""
    }
    if (Test-Path $SettingsFile) {
        $saved = Get-Content $SettingsFile -Raw | ConvertFrom-Json
        foreach ($key in @($s.Keys)) {
            if ($null -ne $saved.$key) { $s[$key] = $saved.$key }
        }
    }

    # Ask only when something is missing, or when asked to (-ChangeSettings).
    $needed = $ChangeSettings -or -not $s.domain -or -not $s.owner_email -or -not $s.cloudflare_account_id
    if ($needed) {
        Write-Host "Press Enter to keep the answer in [brackets]."
        $s.cloudflare_account_id = Read-Answer "Cloudflare account ID" $s.cloudflare_account_id
        $s.domain      = Read-Answer "Your domain at Cloudflare (for example komorebi.dev)" $s.domain
        $s.subdomain   = Read-Answer "Name before the domain (tango gives tango.<domain>)" $s.subdomain
        $s.owner_email = Read-Answer "Your email (the owner)" $s.owner_email
        $others = Read-Answer "Other people's emails, separated by commas (or -  for none)" ($s.allowed_emails -join ",")
        $s.allowed_emails = @($others -split "[,;\s]+" | Where-Object { $_ -and $_ -ne "-" })
        $open = Read-Answer "Let anyone sign up? (yes/no)" ($(if ($s.open_signup) { "yes" } else { "no" }))
        $s.open_signup = ($open -eq "yes")
        $s.backup_repo = Read-Answer "Private GitHub repo for backups, as owner/name (or -  for none)" $s.backup_repo
        if ($s.backup_repo -eq "-") { $s.backup_repo = "" }
        # Optional: an alert service that emails you when Tango stops (see mac/README.md).
        $s.healthcheck_url = Read-Answer "Optional: alert ping address from healthchecks.io (Enter or -  to skip)" $s.healthcheck_url
        if ($s.healthcheck_url -eq "-") { $s.healthcheck_url = "" }
        $s | ConvertTo-Json | Set-Content $SettingsFile
    }

    # The tokens, from the Keychain (asked for once, typed in hidden).
    $tokens = [ordered]@{
        "cloudflare-terraform-token" = "Cloudflare token for Terraform (tunnel, DNS, Access)"
        "workers-ai-token"           = "Cloudflare token for Tango's AI (Workers AI)"
        "backup-token"               = "GitHub token that can write to the backup repo"
    }
    $secrets = @{}
    foreach ($name in $tokens.Keys) {
        $value = Get-KeychainSecret $name
        $wanted = ($name -ne "backup-token") -or $s.backup_repo
        if ($wanted -and ($ChangeSettings -or -not $value)) {
            $typed = Read-Host -MaskInput "$($tokens[$name]) (Enter keeps the saved one)"
            if ($typed) {
                Set-KeychainSecret $name $typed.Trim()
                $value = $typed.Trim()
            }
        }
        if ($wanted -and -not $value) { throw "The $($tokens[$name]) is needed." }
        $secrets[$name] = $value
    }

    Write-Host "Address will be: https://$($s.subdomain).$($s.domain)"
    return @{ settings = $s; secrets = $secrets }
}


# --------------------------------------------------------------------------- 4. Colima and keeping awake

# Writes the login item that starts Colima after every reboot. caffeinate keeps
# the Mac awake for exactly as long as Colima runs (the display may still sleep).
function Install-ColimaAgent {
    Write-Step "Colima (the Linux VM with Incus), started at every login"
    $colima = (Get-Command colima).Source
    # Colima needs limactl, which sits in the same folder (Homebrew's, or /usr/local/bin).
    $programsBin = Split-Path $colima
    $uid = (& id -u).Trim()
    $logFile = Join-Path $TangoDir "colima.log"

    $plist = @"
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<!-- Written by Tango's mac/2-install-tango.ps1. Starts Colima at login and keeps the Mac awake while it runs. -->
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$AgentLabel</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/caffeinate</string>
        <string>-i</string>
        <string>-s</string>
        <string>$colima</string>
        <string>start</string>
        <string>--foreground</string>
        <string>--vm-type</string>
        <string>vz</string>
        <string>--runtime</string>
        <string>incus</string>
        <string>--cpu</string>
        <string>$VmCpus</string>
        <string>--memory</string>
        <string>$VmMemoryGb</string>
        <string>--disk</string>
        <string>$VmDiskGb</string>
    </array>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>$($programsBin):/usr/bin:/bin:/usr/sbin:/sbin</string>
    </dict>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <dict>
        <key>SuccessfulExit</key>
        <false/>
    </dict>
    <key>ThrottleInterval</key>
    <integer>30</integer>
    <key>StandardOutPath</key>
    <string>$logFile</string>
    <key>StandardErrorPath</key>
    <string>$logFile</string>
</dict>
</plist>
"@

    $agentLoaded = Test-Command launchctl print "gui/$uid/$AgentLabel"
    $unchanged = (Test-Path $AgentFile) -and ((Get-Content $AgentFile -Raw) -eq $plist)

    if (-not ($agentLoaded -and $unchanged)) {
        # Stop a Colima that was started some other way, so the login item owns it.
        if ($agentLoaded) {
            & launchctl bootout "gui/$uid/$AgentLabel" *> $null
        } elseif (Test-Command colima status) {
            Invoke-Checked colima stop
        }
        New-Item -ItemType Directory -Force -Path (Split-Path $AgentFile) | Out-Null
        Set-Content -Path $AgentFile -Value $plist -NoNewline
        Invoke-Checked launchctl bootstrap "gui/$uid" $AgentFile
    }

    # Wait for the VM (the first start downloads it and takes a few minutes).
    Write-Host "Waiting for Colima to start..."
    $started = Get-Date
    $deadline = $started.AddMinutes(15)
    $restarted = $false
    while (-not (Test-Command colima status)) {
        if ((Get-Date) -gt $deadline) { throw "Colima didn't start. See $logFile" }
        # The very first start can stop halfway (Incus inside the VM wasn't ready
        # yet): the login item has ended but the VM is half set up. Then stop the
        # VM and start the login item again, once. (Seen on the iMac, 2026-12-25.)
        $job = "$(& launchctl print "gui/$uid/$AgentLabel" 2> $null)"
        $waitedAMinute = ((Get-Date) - $started).TotalSeconds -gt 60
        if ($waitedAMinute -and -not $restarted -and $job -match "state = not running") {
            Write-Host "Colima stopped halfway through its first start. Starting it again."
            & colima stop *> $null
            Invoke-Checked launchctl kickstart "gui/$uid/$AgentLabel"
            $restarted = $true
        }
        Start-Sleep -Seconds 5
    }

    # Point the incus command (and Terraform) at Colima's Incus.
    # (Colima adds a connection named "colima" to the incus command.)
    $default = "$(& incus remote get-default)".Trim()
    if ($default -ne "colima") { Invoke-Checked incus remote switch colima }
    Invoke-Checked incus info --resources *> $null
    Write-Host "Colima is running, and the Mac stays awake while it does."
}


# --------------------------------------------------------------------------- 5. the installed copy of the setup files

# Downloads the newest setup files into the installed copy (~/.tango/setup).
# Everything on this Mac uses that copy, so no cloned folder has to stay around.
function Update-Setup {
    Write-Step "Getting the newest setup files into $SetupDir"
    $download = Join-Path $TangoDir "download"
    $new = "$SetupDir.new"
    Remove-Item $download, $new -Recurse -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force -Path $TangoDir | Out-Null
    & git clone --quiet --depth 1 $RepoUrl $download
    if ($LASTEXITCODE -ne 0) {
        if (-not (Test-Path $SetupDir)) { throw "Couldn't download $RepoUrl." }
        Write-Host "Couldn't download the newest version. Using the installed copy as it is." -ForegroundColor Yellow
        return
    }
    # Keep only what the setup uses. The app itself lives in its container.
    New-Item -ItemType Directory -Force -Path (Join-Path $new "dev") | Out-Null
    Move-Item (Join-Path $download "mac"), (Join-Path $download "terraform") $new
    Move-Item (Join-Path $download "dev/scripts") (Join-Path $new "dev")
    Set-Content -Path (Join-Path $new "VERSION") -Value "$(& git -C $download rev-parse HEAD)"
    Remove-Item $download -Recurse -Force
    # Step out of the folder first if we're in it: it's about to be replaced.
    if ("$PWD".StartsWith($SetupDir)) { Set-Location $HOME }
    # Only now replace the old copy, so a failed download never leaves the Mac without one.
    Remove-Item $SetupDir -Recurse -Force -ErrorAction SilentlyContinue
    Move-Item $new $SetupDir
    Write-Host "Version $((Get-Content (Join-Path $SetupDir "VERSION")).Substring(0, 7))."
}


# --------------------------------------------------------------------------- 6. Terraform

# Hands the settings and tokens to Terraform (as TF_VAR_... variables).
function Set-TerraformVariables($config) {
    $s = $config.settings
    $env:TF_VAR_cloudflare_account_id = $s.cloudflare_account_id
    $env:TF_VAR_cloudflare_api_token  = $config.secrets["cloudflare-terraform-token"]
    $env:TF_VAR_workers_ai_token      = $config.secrets["workers-ai-token"]
    $env:TF_VAR_backup_token          = "$($config.secrets["backup-token"])"
    $env:TF_VAR_domain                = $s.domain
    $env:TF_VAR_subdomain             = $s.subdomain
    $env:TF_VAR_owner_email           = $s.owner_email
    $env:TF_VAR_allowed_emails        = ConvertTo-Json -Compress -InputObject @($s.allowed_emails)
    $env:TF_VAR_open_signup           = $(if ($s.open_signup) { "true" } else { "false" })
    $env:TF_VAR_backup_repo           = $s.backup_repo
    $env:TF_VAR_healthcheck_url       = $s.healthcheck_url
    # Terraform's working files stay in ~/.tango, not in the setup folder.
    $env:TF_DATA_DIR = Join-Path $TangoDir "terraform-data"
    # Where the incus command keeps its connections on a Mac (Terraform's Incus
    # plugin looks in ~/.config/incus otherwise, and doesn't find Colima's).
    $env:INCUS_CONF = Join-Path $HOME "Library/Application Support/incus"
}

# If the Cloudflare account already has email-code sign-in, let Terraform take
# it over instead of trying to make a second one (Cloudflare allows only one).
function Import-ExistingEmailCode($tf, $config) {
    $resource = "cloudflare_zero_trust_access_identity_provider.email_code"
    $inState = & terraform "-chdir=$tf" state list 2> $null
    if ($inState -contains $resource) { return }

    $account = $config.settings.cloudflare_account_id
    $headers = @{ Authorization = "Bearer $($config.secrets["cloudflare-terraform-token"])" }
    $answer = Invoke-RestMethod -Headers $headers `
        -Uri "https://api.cloudflare.com/client/v4/accounts/$account/access/identity_providers"
    $existing = @($answer.result | Where-Object { $_.type -eq "onetimepin" })
    if ($existing.Count -gt 0) {
        Write-Host "Using the email-code sign-in that's already in your Cloudflare account."
        Invoke-Checked terraform "-chdir=$tf" import -input=false $resource "accounts/$account/$($existing[0].id)"
    }
}

# Creates or updates everything in terraform/: the container, the tunnel, the sign-in.
function Invoke-Terraform($config) {
    Write-Step "Terraform: container, tunnel and sign-in"
    $tf = Join-Path $SetupDir "terraform"
    Set-TerraformVariables $config
    Invoke-Checked terraform "-chdir=$tf" init -input=false -upgrade "-backend-config=path=$(Join-Path $TangoDir 'terraform.tfstate')"
    Import-ExistingEmailCode $tf $config
    Write-Host "Terraform shows what it will create or change, then asks. Type yes to go ahead."
    Invoke-Checked terraform "-chdir=$tf" apply
}


# --------------------------------------------------------------------------- 7. data from Azure

# Copies an Azure export folder (or the phone backup) into the container's data volume.
function Import-AzureExport($folder) {
    Write-Step "Loading the data exported from Azure"
    $folder = (Resolve-Path $folder).Path.TrimEnd("/")

    # The phone backup is one .json file: turn it into an export folder first.
    if ($folder.EndsWith(".json")) {
        Write-Host "This is the phone backup. Turning it into an export folder:"
        $lines = @(& python3 (Join-Path $SetupDir "dev/scripts/phone_backup_to_export.py") $folder)
        if ($LASTEXITCODE -ne 0) { throw "Could not read the phone backup." }
        $lines | Select-Object -SkipLast 1 | ForEach-Object { Write-Host $_ }
        $folder = $lines[-1]
    }
    if (-not (Test-Path (Join-Path $folder "tables.json"))) {
        throw "$folder has no tables.json. Is it the folder export_azure.py made?"
    }
    $name = Split-Path $folder -Leaf

    # Data already there? Ask before replacing it (the old data is kept aside).
    if ((Test-Command incus exec tango "--" test -s /var/lib/tango/data/tango.db) -or
        (Test-Command incus exec tango "--" test -s /var/lib/tango/data/tables.json)) {
        Write-Host "The container already has data. It will be moved to /var/lib/tango/data.before-import and replaced." -ForegroundColor Yellow
        if ((Read-Host "Type yes to replace it") -ne "yes") {
            Write-Host "Not imported."
            return
        }
    }

    & incus exec tango -- rm -rf "/var/lib/tango/$name"
    Invoke-Checked incus file push --recursive $folder "tango/var/lib/tango/"
    $commands = @(
        "set -e",
        "systemctl stop tango",
        "cd /var/lib/tango",
        "rm -rf data.before-import",
        "if [ -d data ]; then mv data data.before-import; fi",
        "mv '$name' data",
        "chown -R tango:tango data",
        "systemctl start tango"
    ) -join "; "
    Invoke-Checked incus exec tango "--" bash -c $commands
    Write-Host "Imported $name."
}


# --------------------------------------------------------------------------- 8. checks

# Checks everything works: Tango answers, the tunnel runs, the address shows the sign-in.
function Test-Everything($config) {
    Write-Step "Checking it works"
    $address = "https://$($config.settings.subdomain).$($config.settings.domain)"
    $ok = $true

    # Tango and the tunnel are running inside the container.
    foreach ($service in @("tango", "cloudflared", "tango-update.timer")) {
        if (Test-Command incus exec tango "--" systemctl is-active --quiet $service) {
            Write-Host "  ok    $service is running"
        } else {
            Write-Host "  FAIL  $service isn't running (incus exec tango -- journalctl -u $service)" -ForegroundColor Red
            $ok = $false
        }
    }

    # Tango answers its health page inside the container.
    $code = (& incus exec tango -- curl -s -o /dev/null -w "%{http_code}" -m 10 http://127.0.0.1:8000/api/health)
    if ($code -eq "200") {
        Write-Host "  ok    Tango answers inside the container ($code)"
    } else {
        Write-Host "  FAIL  Tango doesn't answer inside the container ($code)" -ForegroundColor Red
        $ok = $false
    }

    # From outside, the sign-in page (/login) leads to Cloudflare's email-code sign-in.
    # (A brand-new address can take a few minutes to work.)
    $signIn = $false
    for ($try = 1; $try -le 12 -and -not $signIn; $try++) {
        try {
            $reply = Invoke-WebRequest -Uri "$address/login" -MaximumRedirection 0 -SkipHttpErrorCheck -ErrorAction Stop
            $signIn = ("$($reply.Headers.Location)" -like "*cloudflareaccess.com*")
        } catch { }
        if (-not $signIn) { Start-Sleep -Seconds 10 }
    }
    if ($signIn) {
        Write-Host "  ok    $address/login shows Cloudflare's sign-in"
    } else {
        Write-Host "  FAIL  $address/login doesn't show Cloudflare's sign-in yet (try again in a few minutes)" -ForegroundColor Red
        $ok = $false
    }

    Write-Host ""
    if ($ok) {
        Write-Host "All set. Open $address on your iPhone." -ForegroundColor Green
    } else {
        Write-Host "Something isn't working yet. Run this script again, or ask Claude with the lines above." -ForegroundColor Yellow
    }
}


# --------------------------------------------------------------------------- run everything

if ($Update) {
    Update-Setup
    return
}
Test-ThisMac
Install-Programs
$config = Get-Settings
Install-ColimaAgent
Update-Setup
Invoke-Terraform $config
if ($Import) { Import-AzureExport $Import }
Test-Everything $config
