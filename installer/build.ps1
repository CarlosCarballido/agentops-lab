[CmdletBinding()]
param(
    [string]$Python = "python",
    [string]$Iscc = "ISCC.exe",
    [switch]$SkipInstaller
)
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    function Assert-Exit([string]$Step) {
        if ($LASTEXITCODE -ne 0) { throw "$Step failed ($LASTEXITCODE)" }
    }
    & $Python -m unittest discover
    Assert-Exit 'Unit tests'
    & gitleaks git --log-opts='--all' --redact --no-banner .
    Assert-Exit 'Git history scan'
    & gitleaks dir --redact --no-banner --max-target-megabytes 30 installer
    Assert-Exit 'Installer source scan'
    & $Python -m PyInstaller --noconfirm --distpath dist --workpath .local/desktop-work installer/agentops-lab.spec
    Assert-Exit 'PyInstaller'
    & gitleaks dir --redact --no-banner --max-target-megabytes 50 dist/AgentOps-Lab
    Assert-Exit 'Bundle scan'
    $bundle = (Resolve-Path dist/AgentOps-Lab).Path
    $blocked = Get-ChildItem $bundle -Recurse -File -Force |
        Where-Object { $_.Name -match '^(\.env|\.git)|\.(sqlite[\w-]*|db|log|gguf|safetensors|pem|pfx)$' }
    if ($blocked) { throw 'Unexpected sensitive file types in the application bundle' }
    $smoke = Start-Process -FilePath (Join-Path $bundle 'AgentOps-Lab.exe') -ArgumentList '--self-test' -PassThru -Wait -WindowStyle Hidden
    if ($smoke.ExitCode -ne 0) { throw "Packaged desktop smoke test failed ($($smoke.ExitCode))" }

    $version = [regex]::Match((Get-Content installer/agentops-lab.iss -Raw), '(?m)^#define AppVersion "([0-9.]+)"').Groups[1].Value
    if (!$version) { throw 'Installer version missing' }
    $portable = "AgentOps-Lab-Portable-v$version"
    $files = @("$portable.zip")
    & $Python -c "import shutil; shutil.make_archive('dist/$portable', 'zip', 'dist', 'AgentOps-Lab')"
    Assert-Exit 'Portable ZIP'
    if (-not $SkipInstaller) {
        & $Iscc installer/agentops-lab.iss
        Assert-Exit 'Inno Setup'
        $files += "AgentOps-Lab-Setup-v$version.exe"
    }
    $files | ForEach-Object {
        $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path dist $_)).Hash.ToLowerInvariant()
        "$hash  $_"
    } | Set-Content -Encoding ascii dist/SHA256SUMS.txt
} finally {
    Pop-Location
}
