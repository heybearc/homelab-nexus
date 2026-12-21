# Start cloudy-renvis01 services that should be running.
# Windows can time out Automatic services after a slow boot and leave them Stopped.
# Prometheus cannot see that failure while windows_exporter is also Stopped,
# so this healer runs on the guest.
$ErrorActionPreference = 'Continue'
$LogDir = 'C:\ProgramData\Cloudigan'
$LogFile = Join-Path $LogDir 'service-heal.log'
$Required = @('Tailscale', 'windows_exporter', 'QEMU-GA')
$Skip = @(
    'VMTools',
    'VGAuthService',
    'WinDefend',
    'MDCoreSvc',
    'RemoteRegistry',
    'edgeupdate',
    'GoogleUpdaterInternalService',
    'GoogleUpdaterService',
    'QBCFMonitorService',
    'QBUpdateMonitorService',
    'QBVSS',
    'QBWCMonitor'
)

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

function Write-HealLog {
    param([string] $Message)
    $line = '{0} {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Message
    Add-Content -Path $LogFile -Value $line
}

function Test-SkipService {
    param([string] $Name)
    foreach ($skipName in $Skip) {
        if ($Name -eq $skipName -or $Name -like "$skipName*") {
            return $true
        }
    }
    return $false
}

function Start-IfStopped {
    param(
        [string] $Name,
        [string] $Reason
    )
    $svc = Get-Service -Name $Name -ErrorAction SilentlyContinue
    if (-not $svc) {
        Write-HealLog "missing $Name ($Reason)"
        return
    }
    if ($svc.Status -eq 'Running') {
        return
    }
    try {
        Start-Service -Name $Name -ErrorAction Stop
        $svc.WaitForStatus('Running', [TimeSpan]::FromSeconds(60))
        Write-HealLog "started $Name ($Reason) status=$((Get-Service -Name $Name).Status)"
    } catch {
        Write-HealLog "failed $Name ($Reason): $($_.Exception.Message)"
    }
}

Set-Content -Path (Join-Path $LogDir 'service-heal.last') -Value (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')

foreach ($name in $Required) {
    Start-IfStopped -Name $name -Reason 'required'
}

Get-Service | Where-Object {
    $_.StartType -eq 'Automatic' -and
    $_.Status -ne 'Running' -and
    $Required -notcontains $_.Name -and
    -not (Test-SkipService -Name $_.Name)
} | ForEach-Object {
    Start-IfStopped -Name $_.Name -Reason 'automatic'
}
