# Tests a built installer for real, in both modes: installs it silently with the desktop shortcut and starting with
# Windows on, checks the exe, the installed-apps record, the shortcuts, the entry that starts it, the saved
# language and that `vitralis.exe --version` says the version the record shows, installs again over itself, then
# uninstalls and fails if anything is left: files, shortcuts, the record or the installer's own registry key.
# First for this user alone, into a scratch folder under build/; only the first run says so, so the second shows
# that Setup keeps the mode. Then, with administrator rights, as a new user would, naming no mode: that installs
# for all users, into Program Files. The release workflow runs it before uploading the installer.
# It refuses to run over a real installation or its shortcuts. With Vitralis installed, build and test an
# installer with an identity of its own, the same options to both scripts:
#   -AppId <new GUID> -AppName "Vitralis Installer Test" -AppKey "Software\Vitralis Installer Test" -AppMutex VitralisInstallerTest
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Installer,
    # What the installer was built with; the defaults are a release installer's.
    [string]$AppId = 'AB080C02-6AA8-4842-973A-AA93F9C4E128',
    [string]$AppName = 'Vitralis',
    [string]$AppKey = 'Software\Vitralis',
    [string]$AppMutex = 'VitralisRunning'
)

$ErrorActionPreference = 'Stop'
$Installer = (Resolve-Path -LiteralPath $Installer).Path
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$recordPath = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{' + $AppId + '}_is1'
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$startupShortcut = Join-Path ([Environment]::GetFolderPath('Startup')) "$AppName.lnk"
# what each mode writes, besides the program and the entry that starts it with Windows
$oneUser = @{
    Record = "HKCU:\$recordPath"
    Key = "HKCU:\$AppKey"
    Shortcuts = @((Join-Path ([Environment]::GetFolderPath('Programs')) "$AppName.lnk"),
        (Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) "$AppName.lnk"), $startupShortcut)
}
$allUsers = @{
    Record = "HKLM:\$recordPath"
    Key = "HKLM:\$AppKey"
    Shortcuts = @((Join-Path ([Environment]::GetFolderPath('CommonPrograms')) "$AppName.lnk"),
        (Join-Path ([Environment]::GetFolderPath('CommonDesktopDirectory')) "$AppName.lnk"))
}

function Get-StartEntry {
    (Get-ItemProperty -LiteralPath $runKey -Name $AppName -ErrorAction SilentlyContinue).$AppName
}

function Get-Traces($Mode) { @($Mode.Record, $Mode.Key) + $Mode.Shortcuts }

$programFolder = Join-Path $env:ProgramFiles $AppName
foreach ($existing in (Get-Traces $oneUser) + (Get-Traces $allUsers) + $programFolder) {
    if (Test-Path -LiteralPath $existing) {
        throw "An existing $AppName installation or shortcut prevents this test: $existing. Build and test with -AppId, -AppName, -AppKey and -AppMutex of their own to run beside it."
    }
}
if (Get-StartEntry) { throw "An existing $AppName that starts with Windows prevents this test." }

$buildDirectory = Join-Path $projectRoot 'build'
New-Item -ItemType Directory -Force -Path $buildDirectory | Out-Null
$buildDirectory = (Resolve-Path -LiteralPath $buildDirectory).Path
$scratch = Join-Path $buildDirectory ('installer-test-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $scratch | Out-Null

function Invoke-SetupProcess([string]$Program, [string[]]$Options) {
    $process = Start-Process -FilePath $Program -ArgumentList $Options -WindowStyle Hidden -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "$Program failed with exit code $($process.ExitCode)." }
}

function Test-Installed($Mode, $Other, [string]$Folder) {
    $app = Join-Path $Folder 'vitralis.exe'
    if (!(Test-Path -LiteralPath $app)) { throw "The installed exe is missing: $app" }
    foreach ($trace in Get-Traces $Other) {
        if (Test-Path -LiteralPath $trace) { throw "The other mode's $trace was written." }
    }
    $registration = Get-ItemProperty -LiteralPath $Mode.Record
    if ($registration.DisplayName -ne $AppName) { throw "The installed-apps record is named '$($registration.DisplayName)', not '$AppName'." }
    if ($registration.Publisher -ne 'Breren') { throw "The installed-apps record's publisher is '$($registration.Publisher)'." }
    $language = (Get-ItemProperty -LiteralPath $Mode.Key).Language
    if ($language -ne 'Galego') { throw "The saved language is '$language', not Galego." }
    $shell = New-Object -ComObject WScript.Shell
    foreach ($shortcut in $Mode.Shortcuts) {
        if (!(Test-Path -LiteralPath $shortcut)) { throw "A shortcut is missing: $shortcut" }
        if ($shell.CreateShortcut($shortcut).TargetPath -ne $app) { throw "A shortcut points elsewhere: $shortcut" }
    }
    # for one user a shortcut starts it with Windows, else that user's own entry
    $entry = Get-StartEntry
    $expected = if ($Mode.Shortcuts -contains $startupShortcut) { $null } else { "`"$app`"" }
    if ($entry -ne $expected) { throw "The entry that starts it with Windows is '$entry', not '$expected'." }
    $output = Join-Path $scratch 'version.txt'
    $process = Start-Process -FilePath $app -ArgumentList '--version' -RedirectStandardOutput $output -WindowStyle Hidden -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "The installed exe failed with exit code $($process.ExitCode)." }
    $said = (Get-Content -LiteralPath $output -Raw)
    if ($null -eq $said -or $said.Trim() -ne "Vitralis $($registration.DisplayVersion)") {
        throw "The installer says $($registration.DisplayVersion) and the installed exe says '$said'."
    }
}

# A Vitralis open in another person's session only shows its mark there: the uninstaller must stop at it.
function Test-AnotherSession($Mode) {
    $mark = New-Object Threading.Mutex($false, "Global\$AppMutex")
    try {
        $uninstaller = (Get-ItemProperty -LiteralPath $Mode.Record).UninstallString.Trim('"')
        $process = Start-Process -FilePath $uninstaller -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -Wait -PassThru
        if ($process.ExitCode -eq 0 -or !(Test-Path -LiteralPath $Mode.Record)) { throw 'It uninstalled under a Vitralis open in another session.' }
    }
    finally { $mark.Dispose() }
}

# The in-app update of a copy for all users (vitralis.updates.setup), approved by another person's account: it
# installs, leaves nothing but its log, all in the program's folder, and doesn't open Vitralis as that account.
function Test-UpdateByAnother($Mode, [string]$Folder) {
    $log = Join-Path $Folder 'vitralis-update.log'
    Invoke-SetupProcess $Installer @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/ALLUSERS', "/DIR=`"$Folder`"", "/LOG=`"$log`"", '/UPDATE=7', '/REOPENFOR=somebody-else')
    if (!(Select-String -LiteralPath $log -Pattern 'Another account approved the update' -Quiet)) { throw 'The update opened Vitralis as the account that approved it.' }
    if (Test-Path -Path (Join-Path $Folder 'vitralis-update-*.ready')) { throw 'The update left its ready sign.' }
    if (!(Test-Path -LiteralPath $Mode.Record)) { throw 'The update lost the installed-apps record.' }
}

function Test-Mode($Mode, $Other, [string]$Folder, [string[]]$First) {
    $arguments = @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/LANG=gl', '/TASKS=desktopicon,startup')
    try {
        Invoke-SetupProcess $Installer ($arguments + $First)
        Test-Installed $Mode $Other $Folder
        Invoke-SetupProcess $Installer $arguments
        Test-Installed $Mode $Other $Folder
        # what an update leaves beside the exe goes with it
        foreach ($name in 'vitralis.exe.old', 'vitralis-update.log', 'vitralis-update-7.ready') { Set-Content -LiteralPath (Join-Path $Folder $name) -Value 'left' }
        Test-AnotherSession $Mode
        if ($Mode -eq $allUsers) { Test-UpdateByAnother $Mode $Folder }
        Write-Output "PASS: install and reinstall into ${Folder}: shortcuts, installed-apps record, language, start with Windows, version"
    }
    finally {
        $uninstaller = Join-Path $Folder 'unins000.exe'
        if (Test-Path -LiteralPath $uninstaller) {
            Invoke-SetupProcess $uninstaller @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART')
            # the uninstaller finishes by deleting itself, from a copy that runs on after it exits
            $deadline = (Get-Date).AddSeconds(20)
            while ((Test-Path -LiteralPath $Folder) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 250 }
        }
    }
    foreach ($remaining in (Get-Traces $Mode) + $Folder) {
        if (Test-Path -LiteralPath $remaining) { throw "Uninstalling left this behind: $remaining" }
    }
    if (Get-StartEntry) { throw 'Uninstalling left the entry that starts it with Windows.' }
    Write-Output 'PASS: uninstall removed the files, the shortcuts, the record, the registry key and the start entry'
}

try {
    $appDirectory = Join-Path $scratch 'app'
    Test-Mode $oneUser $allUsers $appDirectory @('/CURRENTUSER', ('/DIR="' + $appDirectory + '"'))
    $me = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    if ($me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        Test-Mode $allUsers $oneUser $programFolder @()
    }
    else { Write-Warning 'The installation for all users was not tested: it needs administrator rights.' }
}
finally {
    $resolvedScratch = (Resolve-Path -LiteralPath $scratch).Path
    if ([IO.Path]::GetDirectoryName($resolvedScratch) -ne $buildDirectory) {
        throw "Refusing to delete a scratch folder outside this project's build folder: $resolvedScratch"
    }
    Remove-Item -LiteralPath $resolvedScratch -Recurse -Force
}
