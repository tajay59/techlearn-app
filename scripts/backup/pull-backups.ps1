<#
.SYNOPSIS
Copies TechLearn's encrypted backups off the server to this Windows PC.

.DESCRIPTION
Run by a Task Scheduler task, daily and at logon (scripts/backup/README.md).
Over SFTP, read-only, as the server's techlearn-pull account. Of the server's
runs and the copies here together it keeps what the server keeps: the newest
of each of the last -KeepDays days that have one, and the -KeepNewest newest.
It copies each of those this PC doesn't have into a .partial- folder, checks
every file against the run's SHA256SUMS, and only then gives it its name. It
removes the other copies only when every copy this time checked out. The
copies stay encrypted: the backup key is not needed here.

With -PingUrlFile, Healthchecks.io or an Uptime Kuma push monitor is told how
it went. The file holds its address, which is a secret, so it isn't passed on
the command line.

Windows PowerShell 5.1 and the OpenSSH client that comes with Windows.

.EXAMPLE
powershell -NoProfile -ExecutionPolicy Bypass -File pull-backups.ps1 -From techlearn-pull@server -Dest D:\TechLearnBackups -Key $HOME\.ssh\techlearn_pull -PingUrlFile $HOME\.ssh\techlearn_pull_ping.txt
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$From,
    [Parameter(Mandatory = $true)][string]$Dest,
    [int]$Port = 22,
    [string]$Key = '',
    [string]$KnownHosts = '',
    [ValidateRange(1, 1000)][int]$KeepDays = 7,
    [ValidateRange(0, 1000)][int]$KeepNewest = 2,
    [int]$MaxAgeHours = 72,
    [string]$PingUrlFile = ''
)

$ErrorActionPreference = 'Stop'
$RunRe = '^20\d{6}T\d{6}Z$'
$Sftp = Join-Path $env:SystemRoot 'System32\OpenSSH\sftp.exe'
if (-not (Test-Path $Sftp)) { $Sftp = 'sftp.exe' }

# Write-Host, not Write-Output: inside a function, output would become part of
# what the function returns.
function Write-Log([string]$Message) {
    Write-Host ('{0} {1}' -f [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'), $Message)
}

$PingUrl = ''
if ($PingUrlFile) { $PingUrl = (Get-Content -Raw -Path $PingUrlFile).Trim() }

# How it went: '' = a good copy, 'start', 'fail', 'offline' (no connection to
# the server, but a recent copy is here). Never fails the run, never prints the
# URL.
function Send-Ping([string]$What, [string]$Body) {
    if (-not $PingUrl) { return }
    if ($PingUrl -match '^(.+/api/push/[^/?]+)') {
        # A laptop is often without a connection, so 'offline' says nothing.
        if ($What -eq 'start' -or $What -eq 'offline') { return }
        $status = if ($What) { 'down' } else { 'up' }
        $u = '{0}?status={1}&msg={2}' -f $Matches[1], $status, [uri]::EscapeDataString($Body)
    } else {
        # Healthchecks.io
        if ($What -eq 'offline') { $What = 'fail' }
        $u = $PingUrl.TrimEnd('/')
        if ($What) { $u = "$u/$What" }
    }
    try {
        Invoke-WebRequest -Uri $u -Method Post -Body $Body -UseBasicParsing -TimeoutSec 10 | Out-Null
    } catch {
        Write-Log "warning: couldn't report how it went"
    }
}

function Stop-Run([string]$Message, [string]$What = 'fail') {
    Write-Log "ERROR: $Message"
    Send-Ping $What $Message
    exit 1
}

# Runs sftp with the given batch commands; returns its exit code and output.
function Invoke-SftpBatch([string[]]$Commands) {
    $batch = [System.IO.Path]::GetTempFileName()
    [System.IO.File]::WriteAllLines($batch, $Commands)
    $sargs = @('-b', $batch, '-q', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20', '-P', "$Port")
    if ($Key) { $sargs += @('-i', $Key, '-o', 'IdentitiesOnly=yes') }
    if ($KnownHosts) { $sargs += @('-o', "UserKnownHostsFile=$KnownHosts") }
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $out = & $Sftp @sargs $From 2>&1 | ForEach-Object { "$_" }
    $code = $LASTEXITCODE
    $ErrorActionPreference = $old
    Remove-Item -LiteralPath $batch -Force
    return @{ Code = $code; Out = @($out) }
}

# Every file SHA256SUMS lists is there and matches, and it lists at least one.
function Test-Run([string]$Dir) {
    $sums = Join-Path $Dir 'SHA256SUMS'
    if (-not (Test-Path -LiteralPath $sums)) { Write-Log "$(Split-Path $Dir -Leaf): no SHA256SUMS"; return $false }
    $n = 0
    foreach ($line in Get-Content -LiteralPath $sums) {
        if (-not $line.Trim()) { continue }
        if ($line -notmatch '^([0-9a-fA-F]{64}) [ *](?:\./)?(.+)$') { Write-Log "bad line in SHA256SUMS: $line"; return $false }
        $file = Join-Path $Dir $Matches[2]
        $want = $Matches[1].ToLower()
        if (-not (Test-Path -LiteralPath $file)) { Write-Log "missing $($Matches[2])"; return $false }
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLower() -ne $want) { Write-Log "checksum differs: $($Matches[2])"; return $false }
        $n++
    }
    return ($n -gt 0)
}

function Get-LocalRuns {
    @(Get-ChildItem -LiteralPath $Dest -Directory | Where-Object { $_.Name -match $RunRe } | Sort-Object Name | ForEach-Object { $_.Name })
}

function Get-AgeHours([string]$Run) {
    $time = [DateTime]::ParseExact($Run, "yyyyMMdd'T'HHmmss'Z'", [Globalization.CultureInfo]::InvariantCulture,
        [Globalization.DateTimeStyles]::AssumeUniversal -bor [Globalization.DateTimeStyles]::AdjustToUniversal)
    return [int][Math]::Floor(([DateTime]::UtcNow - $time).TotalHours)
}

# Of these runs, those to keep. A day is the UTC date in a run's name.
function Select-RunsToKeep([string[]]$Runs) {
    $days = @{}
    $n = 0
    foreach ($run in @($Runs | Sort-Object -Unique -Descending)) {
        $n++
        $day = $run.Substring(0, 8)
        $newDay = -not $days.ContainsKey($day)
        $days[$day] = $true
        if ($n -le $KeepNewest -or ($newDay -and $days.Count -le $KeepDays)) { $run }
    }
}

New-Item -ItemType Directory -Force -Path $Dest | Out-Null
Send-Ping 'start' ''

$list = Invoke-SftpBatch @('ls -1')
if ($list.Code -ne 0) {
    $msg = "couldn't list the server's backups: $($list.Out | Select-Object -Last 1)"
    $local = @(Get-LocalRuns)
    if ($local.Count -eq 0) { Stop-Run "$msg. No copy is here yet" }
    $ageH = Get-AgeHours $local[-1]
    $msg += ". The newest copy here is $ageH h old"
    if ($ageH -le $MaxAgeHours) { Stop-Run $msg 'offline' }
    Stop-Run $msg
}
$remote = @($list.Out | ForEach-Object { $_.Trim() -replace '^\./', '' } | Where-Object { $_ -match $RunRe } | Sort-Object)
if ($remote.Count -eq 0) { Stop-Run 'the server lists no backups' }

# What to keep, of the server's runs and the copies here together.
$keepSet = @(Select-RunsToKeep (@($remote) + @(Get-LocalRuns)))

Get-ChildItem -LiteralPath $Dest -Directory -Filter '.partial-*' | Remove-Item -Recurse -Force
$pulled = 0
$failed = 0
foreach ($run in $remote) {
    if (Test-Path -LiteralPath (Join-Path $Dest $run)) { continue }
    if ($keepSet -notcontains $run) { continue }
    $tmp = Join-Path $Dest ".partial-$run"
    New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    # sftp reads a backslash in quotes as an escape: give it forward slashes.
    $get = Invoke-SftpBatch @(('lcd "{0}"' -f $tmp.Replace('\', '/')), ('get -R "{0}"' -f $run))
    if ($get.Code -eq 0 -and (Test-Run (Join-Path $tmp $run))) {
        Move-Item -LiteralPath (Join-Path $tmp $run) -Destination (Join-Path $Dest $run)
        Remove-Item -LiteralPath $tmp -Recurse -Force
        $pulled++
        Write-Log "copied $run"
    } else {
        $failed++
        Write-Log "couldn't copy $run"
        Remove-Item -LiteralPath $tmp -Recurse -Force
    }
}

$local = Get-LocalRuns
if ($local.Count -eq 0) { Stop-Run "no copy here after the run ($failed failed)" }
$newest = $local[-1]
$ageH = Get-AgeHours $newest

$removed = 0
if ($failed -eq 0) {
    foreach ($old in $local) {
        if ($keepSet -contains $old) { continue }
        Remove-Item -LiteralPath (Join-Path $Dest $old) -Recurse -Force
        $removed++
        Write-Log "removed old copy $old"
    }
}

$msg = "copied $pulled, failed $failed, removed $removed; $((Get-LocalRuns).Count) copies here, the newest $newest ($ageH h old)"
if ($failed -gt 0) { Stop-Run "$msg. Old copies kept because a copy failed" }
if ($ageH -gt $MaxAgeHours) { Stop-Run "$msg. That is older than $MaxAgeHours h: is the server still making backups?" }
Write-Log $msg
Send-Ping '' $msg
