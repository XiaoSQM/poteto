#requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$InstallRoot,
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9 _-]+$')][string]$ProfileDirectory,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
# Use the original installation entry point. Resolving a junction may change the data root.
if (-not [IO.Path]::IsPathFullyQualified($InstallRoot) -or $InstallRoot.StartsWith('\\')) {
    throw 'Specify the original, fully qualified local Ego Lite installation directory.'
}
$root = $InstallRoot
$exe = Join-Path $root 'Application\ego.exe'
$cli = Join-Path $root 'Application\Current\ego-browser.exe'
$data = Join-Path $root 'User Data'
$profileDir = $ProfileDirectory
foreach ($path in @($exe, $cli, "$data\Local State", "$data\$profileDir\Preferences")) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw 'Missing Ego Lite files. Check the installation and the selected existing profile.'
    }
}
$info = (Get-Content -LiteralPath "$data\Local State" -Raw -Encoding UTF8 |
    ConvertFrom-Json -AsHashtable).profile.info_cache[$profileDir]
if (-not ($info.ego_import_source_browser -and $info.ego_import_source_profile_dir)) {
    throw 'Imported Ego Lite profile not verified. No new profile will be created.'
}

function Get-VerifiedEgoLiteState {
    $processes = @(Get-CimInstance Win32_Process -Filter "Name='ego.exe'" |
        Where-Object { $_.ExecutablePath -eq $exe })
    if (-not $processes) { return 'Stopped' }
    $main = @($processes | Where-Object { $_.CommandLine -and $_.CommandLine -notmatch '--type=' })
    if ($main.Count -ne 1) { return 'Unverified' }
    $handler = $processes | Where-Object {
        $_.ParentProcessId -eq $main[0].ProcessId -and $_.CommandLine -match '--type=crashpad-handler'
    } | Select-Object -First 1
    if ($handler -and $handler.CommandLine -match '--user-data-dir="?([^"]+?\\User Data)"?(?:\s|$)' -and $Matches[1] -eq $data) {
        return 'Verified'
    }
    return 'Unverified'
}

$status = Get-VerifiedEgoLiteState
$started = $false
if ($status -eq 'Stopped' -and -not $CheckOnly) {
    # The existing Lite product path selects its existing user data without an override.
    Start-Process -FilePath $exe -WindowStyle Hidden -ArgumentList ('--profile-directory="' + $profileDir + '"')
    $started = $true
    $status = 'Starting'
}
if ($status -notin 'Verified','Stopped') {
    $deadline = [DateTime]::UtcNow.AddSeconds(15)
    do {
        Start-Sleep -Milliseconds 300
        $status = Get-VerifiedEgoLiteState
    } until ($status -eq 'Verified' -or [DateTime]::UtcNow -ge $deadline)
    if ($status -ne 'Verified') { throw 'Ego Lite data root not confirmed. Stop before using the CLI.' }
}
[pscustomobject]@{ State = $status; Started = $started; ProfileId = $profileDir; Cli = $cli }
