# Install the cloudy-renvis01 service healer as SYSTEM.
$ErrorActionPreference = 'Stop'
$Root = 'C:\ProgramData\Cloudigan'
$Script = Join-Path $Root 'renvis-service-heal.ps1'
$TaskName = 'Cloudigan-Renvis-ServiceHeal'

New-Item -ItemType Directory -Force -Path $Root | Out-Null
if (-not (Test-Path $Script)) {
    throw "Missing $Script"
}

# Give slow boots more than the default 30-45s before SCM marks a service failed.
New-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control' -Name 'ServicesPipeTimeout' -PropertyType DWord -Value 120000 -Force | Out-Null

$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Script`""
$boot = New-ScheduledTaskTrigger -AtStartup
$boot.Delay = 'PT3M'
$repeat = New-ScheduledTaskTrigger -Once -At ((Get-Date).AddMinutes(1)) -RepetitionInterval (New-TimeSpan -Minutes 2) -RepetitionDuration (New-TimeSpan -Days 3650)
$principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger @($boot, $repeat) -Principal $principal -Settings $settings -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Output "installed $TaskName"
