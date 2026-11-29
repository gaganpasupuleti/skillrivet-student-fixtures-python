# SkillRivet system precheck — runs without Python
param(
    [Parameter(Mandatory = $true)][string]$ProjectRoot,
    [Parameter(Mandatory = $true)][string]$ProjectId,
    [string]$RequirementsPath = ""
)

$ErrorActionPreference = "Continue"
$PrecheckVersion = "1.0.0"
$ReportSchema = "1.0.0"

function Write-Report($results, $manifest) {
    $mandatory = @($results | Where-Object { $_.mandatory })
    $fail = @($mandatory | Where-Object { $_.status -eq "FAIL" })
    $warn = @($results | Where-Object { $_.status -eq "WARN" })
    $overall = "ready"
    if ($fail.Count -gt 0) { $overall = "not-ready" }
    elseif ($warn.Count -gt 0) { $overall = "partial" }

    $os = Get-CimInstance Win32_OperatingSystem
    $report = @{
        reportSchemaVersion = $ReportSchema
        precheckVersion     = $PrecheckVersion
        projectId           = $ProjectId
        learningPackageVersion = $manifest.learningPackageVersion
        generatedAt         = (Get-Date).ToUniversalTime().ToString("o")
        operatingSystem     = "$($os.Caption) $($os.Version)"
        architecture        = $env:PROCESSOR_ARCHITECTURE
        runtimeVersions     = @{}
        summary             = @{
            overallReadinessStatus = $overall
            PASS                   = ($results | Where-Object { $_.status -eq "PASS" }).Count
            FAIL                   = $fail.Count
            WARN                   = $warn.Count
            SKIPPED                = ($results | Where-Object { $_.status -eq "SKIPPED" }).Count
        }
        results               = $results
        disclaimer            = "Self-reported local precheck — verify before installing software."
    }
    if (Get-Command python -ErrorAction SilentlyContinue) {
        $v = & python --version 2>&1
        $report.runtimeVersions["python"] = "$v"
    }
    if (Get-Command java -ErrorAction SilentlyContinue) {
        $jv = & java -version 2>&1 | Select-Object -First 1
        $report.runtimeVersions["java"] = "$jv"
    }
    $outDir = Join-Path $ProjectRoot "reports"
    New-Item -ItemType Directory -Force -Path $outDir | Out-Null
    $path = Join-Path $outDir "system-readiness.json"
    $report | ConvertTo-Json -Depth 8 | Set-Content -Path $path -Encoding utf8
    Write-Host "SkillRivet precheck $PrecheckVersion -> $path"
    Write-Host "Overall: $overall"
    if ($overall -eq "ready") { exit 0 } elseif ($overall -eq "partial") { exit 2 } else { exit 1 }
}

$toolkit = Join-Path $ProjectRoot "toolkit\skillrivet-validator"
if (-not $RequirementsPath) {
    $RequirementsPath = Join-Path $toolkit "requirements\$ProjectId\v1.0.0\requirements.json"
}
if (-not (Test-Path $RequirementsPath)) {
    Write-Error "requirements.json not found: $RequirementsPath"
    exit 3
}
$manifest = Get-Content $RequirementsPath -Raw | ConvertFrom-Json
$results = @()

function Add-Result($req, $status, $observed) {
    return @{
        requirementId   = $req.id
        name            = $req.name
        category        = $req.category
        mandatory       = [bool]$req.mandatory
        stage           = $req.stage
        status          = $status
        expectedBehavior = $req.name
        observedBehavior = $observed
        installGuidanceId = $req.installGuidanceId
    }
}

# OS
if ($manifest.requirements | Where-Object { $_.detector -eq "os-windows" }) {
    $ok = $env:OS -match "Windows"
    $results += Add-Result (@{ id = "REQ-OS-WIN"; name = "Windows"; category = "os"; mandatory = $true; stage = "precheck" }) $(if ($ok) { "PASS" } else { "FAIL" }) $env:OS
}

# Disk / RAM
$drive = (Get-Item $ProjectRoot).PSDrive.Name
$freeMb = [math]::Round((Get-PSDrive $drive).Free / 1MB)
$ramMb = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1MB)
$minDisk = [int]$manifest.minimumDiskMbFree
$minRam = [int]$manifest.minimumRamMb
$results += @{
    requirementId = "REQ-DISK"; name = "Free disk space"; mandatory = $true; category = "resource"
    status = $(if ($freeMb -ge $minDisk) { "PASS" } else { "FAIL" }); observedBehavior = "${freeMb}MB free (need ${minDisk}MB)"
    expectedBehavior = ">= ${minDisk}MB"; stage = "precheck"
}
$results += @{
    requirementId = "REQ-RAM"; name = "RAM"; mandatory = $false; category = "resource"
    status = $(if ($ramMb -ge $minRam) { "PASS" } else { "WARN" }); observedBehavior = "${ramMb}MB"
    expectedBehavior = ">= ${minRam}MB recommended"; stage = "precheck"
}

foreach ($req in $manifest.requirements) {
    $d = $req.detector
    if ($d -eq "os-windows") { continue }
    switch ($d) {
        "python-min" {
            $found = $false
            $obs = "not found"
            foreach ($cmd in @("python", "py")) {
                if (Get-Command $cmd -ErrorAction SilentlyContinue) {
                    $out = & $cmd --version 2>&1
                    $obs = "$out"
                    if ($out -match "3\.(\d+)") {
                        $minor = [int]$Matches[1]
                        if ($minor -ge 10) { $found = $true }
                    }
                    break
                }
            }
            $st = if ($found) { "PASS" } elseif ($req.mandatory) { "FAIL" } else { "WARN" }
            $results += Add-Result $req $st $obs
        }
        "pip" {
            $ok = $false
            $obs = "pip not available"
            if (Get-Command python -ErrorAction SilentlyContinue) {
                $out = & python -m pip --version 2>&1
                if ($LASTEXITCODE -eq 0) { $ok = $true; $obs = $out }
            }
            $results += Add-Result $req $(if ($ok) { "PASS" } else { "FAIL" }) $obs
        }
        "java-min" {
            $ok = $false
            $obs = "java not found"
            if (Get-Command java -ErrorAction SilentlyContinue) {
                $out = & java -version 2>&1 | Out-String
                $obs = $out.Trim()
                if ($out -match 'version "17' -or $out -match 'version "1\.17' -or $out -match "17\.") { $ok = $true }
            }
            $results += Add-Result $req $(if ($ok) { "PASS" } else { "FAIL" }) $obs
        }
        "git" {
            $ok = Get-Command git -ErrorAction SilentlyContinue
            $obs = if ($ok) { (& git --version) } else { "git missing" }
            $results += Add-Result $req $(if ($ok) { "PASS" } else { "FAIL" }) $obs
        }
        "maven-wrapper" {
            $rel = $req.relativePath
            $p = Join-Path $ProjectRoot ($rel -replace "/", "\")
            $ok = Test-Path $p
            $results += Add-Result $req $(if ($ok) { "PASS" } else { "FAIL" }) $(if ($ok) { "found $rel" } else { "missing $rel" })
        }
        "tcp-port-free" {
            $port = [int]$req.port
            $inUse = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
            $ok = -not $inUse
            $results += Add-Result $req $(if ($ok) { "PASS" } else { "FAIL" }) $(if ($ok) { "port $port free" } else { "port $port in use" })
        }
        "https-reach" {
            try {
                $r = Invoke-WebRequest -Uri $req.url -UseBasicParsing -TimeoutSec 8 -Method Head
                $results += Add-Result $req "PASS" "HTTP $($r.StatusCode)"
            } catch {
                $results += Add-Result $req "FAIL" $_.Exception.Message
            }
        }
        "sqlite-bundled" {
            $results += Add-Result $req "PASS" "SQLite via Python stdlib when Python installed"
        }
        "h2-embedded" {
            $results += Add-Result $req "PASS" "H2 embedded in Spring Boot"
        }
        default {
            if ($req.id) {
                $results += Add-Result $req "SKIPPED" "detector not implemented: $d"
            }
        }
    }
}

# Write permission
try {
    $test = Join-Path $ProjectRoot ".skillrivet\precheck-write-test"
    New-Item -ItemType Directory -Force -Path (Split-Path $test) | Out-Null
    Set-Content -Path $test -Value "ok" -Encoding utf8
    Remove-Item $test -Force
    $results += @{
        requirementId = "REQ-WRITE"; name = "Project folder writable"; mandatory = $true; category = "filesystem"
        status = "PASS"; observedBehavior = "OK"; stage = "precheck"
    }
} catch {
    $results += @{
        requirementId = "REQ-WRITE"; name = "Project folder writable"; mandatory = $true; category = "filesystem"
        status = "FAIL"; observedBehavior = $_.Exception.Message; stage = "precheck"
    }
}

Write-Report $results $manifest