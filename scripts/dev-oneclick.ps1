param(
    [switch]$RunIntegration,
    [switch]$SkipFrontendBuild,
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 3000,
    [string]$E2EBaseUrl = "http://localhost:8000"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Assert-Command {
    param([string]$CommandName)
    if (-not (Get-Command $CommandName -ErrorAction SilentlyContinue)) {
        throw "Missing required command: $CommandName"
    }
}

function Invoke-LoggedCommand {
    param(
        [string]$FilePath,
        [string[]]$Arguments,
        [string]$WorkingDirectory
    )
    Write-Host "[$WorkingDirectory] $FilePath $($Arguments -join ' ')" -ForegroundColor DarkGray
    Push-Location $WorkingDirectory
    try {
        & $FilePath @Arguments
        if ($LASTEXITCODE -ne 0) {
            throw "Command failed with exit code ${LASTEXITCODE}: $FilePath $($Arguments -join ' ')"
        }
    }
    finally {
        Pop-Location
    }
}

function Import-DotEnv {
    param([string]$DotEnvPath)

    if (-not (Test-Path $DotEnvPath)) {
        return
    }

    foreach ($rawLine in Get-Content $DotEnvPath) {
        $line = $rawLine.Trim()
        if (-not $line -or $line.StartsWith("#")) {
            continue
        }
        if ($line -notmatch "^\s*([^=]+?)\s*=\s*(.*)\s*$") {
            continue
        }
        $key = $Matches[1].Trim()
        $value = $Matches[2].Trim()
        if (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'"))) {
            $value = $value.Substring(1, $value.Length - 2)
        }
        Set-Item -Path "env:$key" -Value $value
    }
}

function Wait-HttpReady {
    param(
        [string]$Url,
        [int]$TimeoutSeconds = 60
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $Url -Method Get -TimeoutSec 5 -UseBasicParsing
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                return
            }
        }
        catch {
            Start-Sleep -Seconds 2
            continue
        }
        Start-Sleep -Seconds 1
    }
    throw "Timed out waiting for HTTP endpoint: $Url"
}

function Test-HttpReady {
    param([string]$Url)
    try {
        $response = Invoke-WebRequest -Uri $Url -Method Get -TimeoutSec 3 -UseBasicParsing
        return ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500)
    }
    catch {
        return $false
    }
}

function Test-TcpPortOpen {
    param([int]$Port)
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $async = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
        $connected = $async.AsyncWaitHandle.WaitOne(1000, $false)
        if (-not $connected) {
            return $false
        }
        $client.EndConnect($async) | Out-Null
        return $true
    }
    catch {
        return $false
    }
    finally {
        $client.Close()
    }
}

function Get-EnvVarValue {
    param([string]$Name)
    return [Environment]::GetEnvironmentVariable($Name)
}

function Has-AnyEnvValue {
    param([string[]]$Names)
    foreach ($name in $Names) {
        $value = Get-EnvVarValue -Name $name
        if (-not [string]::IsNullOrWhiteSpace($value)) {
            return $true
        }
    }
    return $false
}

function Warn-DeprecatedEnvUsage {
    $deprecatedMap = @{
        "OPENAI_API_KEY"      = "LLM_API_KEY"
        "OPENAI_BASE_URL"     = "LLM_BASE_URL"
        "CHAT_MODEL"          = "LLM_MODEL"
        "DASHSCOPE_API_KEY"   = "EMBEDDING_API_KEY"
        "EMBEDDING_DIMENSIONS" = "EMBEDDING_DIMENSION"
    }

    foreach ($deprecatedName in $deprecatedMap.Keys) {
        $deprecatedValue = Get-EnvVarValue -Name $deprecatedName
        if ([string]::IsNullOrWhiteSpace($deprecatedValue)) {
            continue
        }
        $canonicalName = $deprecatedMap[$deprecatedName]
        $canonicalValue = Get-EnvVarValue -Name $canonicalName
        if ([string]::IsNullOrWhiteSpace($canonicalValue)) {
            Write-Warning "Deprecated env var detected: $deprecatedName. Please migrate to $canonicalName."
        }
        else {
            Write-Warning "Deprecated env var detected: $deprecatedName. Value from $canonicalName will be used."
        }
    }
}

function Assert-ComposeServiceUp {
    param(
        [string]$ComposePsOutput,
        [string]$ContainerName
    )
    $pattern = "(?m)^$ContainerName\s+.*\s+Up\b"
    if ($ComposePsOutput -notmatch $pattern) {
        throw "Service check failed: $ContainerName is not Up. `n$ComposePsOutput"
    }
}

function Assert-EnvForIntegration {
    $required = @(
        "DATABASE_URL",
        "REDIS_URL",
        "OBJECT_STORAGE_ENDPOINT",
        "OBJECT_STORAGE_BUCKET",
        "OBJECT_STORAGE_ACCESS_KEY",
        "OBJECT_STORAGE_SECRET_KEY",
        "EMBEDDING_PROVIDER",
        "EMBEDDING_API_KEY",
        "EMBEDDING_BASE_URL",
        "EMBEDDING_MODEL",
        "EMBEDDING_DIMENSION",
        "LLM_PROVIDER",
        "LLM_API_KEY",
        "LLM_BASE_URL",
        "LLM_MODEL"
    )
    $fallbackAliases = @{
        "EMBEDDING_API_KEY" = @("DASHSCOPE_API_KEY")
        "EMBEDDING_DIMENSION" = @("EMBEDDING_DIMENSIONS")
        "LLM_API_KEY" = @("OPENAI_API_KEY")
        "LLM_BASE_URL" = @("OPENAI_BASE_URL")
        "LLM_MODEL" = @("CHAT_MODEL")
    }
    $missing = @()
    foreach ($name in $required) {
        $value = Get-EnvVarValue -Name $name
        if (-not [string]::IsNullOrWhiteSpace($value)) {
            continue
        }

        if ($fallbackAliases.ContainsKey($name)) {
            $aliases = $fallbackAliases[$name]
            $hasAliasValue = Has-AnyEnvValue -Names $aliases
            if ($hasAliasValue) {
                Write-Warning "Using deprecated env alias for $name. Please migrate to the canonical variable name."
                continue
            }
        }
        $missing += $name
    }
    if ($missing.Count -gt 0) {
        throw "Missing integration environment variables: $($missing -join ', ')"
    }

    Warn-DeprecatedEnvUsage
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$backendDir = Join-Path $repoRoot "backend"
$frontendDir = Join-Path $repoRoot "frontend"
$backendEnvPath = Join-Path $backendDir ".env"
$rootEnvExamplePath = Join-Path $repoRoot ".env.example"
$backendPython = Join-Path $backendDir ".venv312\Scripts\python.exe"

Write-Step "Validating prerequisites"
Assert-Command "docker"
Assert-Command "py"
Assert-Command "npm.cmd"

if (-not (Test-Path $backendEnvPath)) {
    if (-not (Test-Path $rootEnvExamplePath)) {
        throw "Missing env template: $rootEnvExamplePath"
    }
    Write-Step "Creating backend/.env from .env.example"
    Copy-Item -Path $rootEnvExamplePath -Destination $backendEnvPath -Force
    Write-Warning "Created backend/.env. Please paste real LLM/Embedding API keys before running -RunIntegration."
}

Write-Step "Loading backend/.env into current process environment"
Import-DotEnv -DotEnvPath $backendEnvPath
Warn-DeprecatedEnvUsage

Write-Step "Starting infrastructure containers"
Invoke-LoggedCommand -FilePath "docker" -Arguments @("compose", "up", "-d") -WorkingDirectory $repoRoot
$composePs = (& docker compose ps) | Out-String
if ($LASTEXITCODE -ne 0) {
    throw "Failed to run 'docker compose ps'."
}
Assert-ComposeServiceUp -ComposePsOutput $composePs -ContainerName "learnflow_postgres"
Assert-ComposeServiceUp -ComposePsOutput $composePs -ContainerName "learnflow_redis"
Assert-ComposeServiceUp -ComposePsOutput $composePs -ContainerName "learnflow_minio"

Write-Step "Preparing backend Python environment"
if (-not (Test-Path $backendPython)) {
    Invoke-LoggedCommand -FilePath "py" -Arguments @("-3.12", "-m", "venv", ".venv312") -WorkingDirectory $backendDir
}
Invoke-LoggedCommand -FilePath $backendPython -Arguments @("-m", "pip", "install", "--upgrade", "pip") -WorkingDirectory $backendDir
Invoke-LoggedCommand -FilePath $backendPython -Arguments @("-m", "pip", "install", "-r", "requirements.txt") -WorkingDirectory $backendDir
Invoke-LoggedCommand -FilePath $backendPython -Arguments @("-m", "alembic", "upgrade", "head") -WorkingDirectory $backendDir

Write-Step "Starting backend"
$backendUrl = "http://localhost:$BackendPort/health"
$backendProcess = $null
if (Test-HttpReady -Url $backendUrl) {
    Write-Host "Backend already responding on :$BackendPort, reusing existing process." -ForegroundColor DarkYellow
}
else {
    if (Test-TcpPortOpen -Port $BackendPort) {
        Write-Host "Port $BackendPort is already in use. Waiting for /health to become ready..." -ForegroundColor DarkYellow
        Wait-HttpReady -Url $backendUrl -TimeoutSeconds 120
    }
    else {
        $backendArgs = @("-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "$BackendPort")
        $backendProcess = Start-Process -FilePath $backendPython -ArgumentList $backendArgs -WorkingDirectory $backendDir -WindowStyle Hidden -PassThru
        Wait-HttpReady -Url $backendUrl -TimeoutSeconds 180
    }
}

Write-Step "Preparing frontend"
Invoke-LoggedCommand -FilePath "npm.cmd" -Arguments @("install") -WorkingDirectory $frontendDir
if (-not $SkipFrontendBuild) {
    Invoke-LoggedCommand -FilePath "npm.cmd" -Arguments @("run", "build") -WorkingDirectory $frontendDir
}

Write-Step "Starting frontend"
$frontendArgs = @("run", "dev")
if ($FrontendPort -ne 3000) {
    $frontendArgs = @("exec", "--", "next", "dev", "-p", "$FrontendPort")
}
$frontendUrl = "http://localhost:$FrontendPort"
$frontendProcess = $null
if (Test-HttpReady -Url $frontendUrl) {
    Write-Host "Frontend already responding on :$FrontendPort, reusing existing process." -ForegroundColor DarkYellow
}
else {
    if (Test-TcpPortOpen -Port $FrontendPort) {
        Write-Host "Port $FrontendPort is already in use. Waiting for frontend endpoint..." -ForegroundColor DarkYellow
        Wait-HttpReady -Url $frontendUrl -TimeoutSeconds 120
    }
    else {
        $frontendProcess = Start-Process -FilePath "npm.cmd" -ArgumentList $frontendArgs -WorkingDirectory $frontendDir -WindowStyle Hidden -PassThru
        Wait-HttpReady -Url $frontendUrl -TimeoutSeconds 180
    }
}

if ($RunIntegration) {
    Write-Step "Running real integration test"
    Assert-EnvForIntegration
    $env:RUN_REAL_INTEGRATION_TESTS = "1"
    $env:E2E_BASE_URL = $E2EBaseUrl
    Invoke-LoggedCommand -FilePath $backendPython -Arguments @("-m", "pytest", "-q", "tests/integration/test_real_e2e_flow.py") -WorkingDirectory $backendDir
}

Write-Step "All services are ready"
Write-Host "Backend URL : http://localhost:$BackendPort" -ForegroundColor Green
Write-Host "Frontend URL: http://localhost:$FrontendPort" -ForegroundColor Green
if ($backendProcess) {
    Write-Host "Backend PID : $($backendProcess.Id)" -ForegroundColor Green
}
else {
    Write-Host "Backend PID : (reused existing process)" -ForegroundColor Green
}
if ($frontendProcess) {
    Write-Host "Frontend PID: $($frontendProcess.Id)" -ForegroundColor Green
}
else {
    Write-Host "Frontend PID: (reused existing process)" -ForegroundColor Green
}
Write-Host ""
Write-Host "Stop commands:" -ForegroundColor Yellow
if ($backendProcess -and $frontendProcess) {
    Write-Host "Stop-Process -Id $($backendProcess.Id),$($frontendProcess.Id) -Force"
}
elseif ($backendProcess) {
    Write-Host "Stop-Process -Id $($backendProcess.Id) -Force"
}
elseif ($frontendProcess) {
    Write-Host "Stop-Process -Id $($frontendProcess.Id) -Force"
}
else {
    Write-Host "Both services were already running. Stop them from your existing terminals/process manager."
}
