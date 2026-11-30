$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ContainerName = if ($env:CONTAINER_NAME) { $env:CONTAINER_NAME } else { "pm-app" }
$ImageName = if ($env:IMAGE_NAME) { $env:IMAGE_NAME } else { "pm-app" }
$Port = if ($env:PORT) { $env:PORT } else { "8000" }

Push-Location $ProjectRoot
try {
    if (-not (Test-Path ".env")) {
        throw "Missing .env. Copy .env.example to .env and configure it first."
    }

    $ExistingContainers = @(docker ps --all --format "{{.Names}}")
    if ($LASTEXITCODE -ne 0) { throw "Could not query Docker containers." }
    if ($ExistingContainers -contains $ContainerName) {
        $RunningContainers = @(docker ps --format "{{.Names}}")
        if ($LASTEXITCODE -ne 0) { throw "Could not query running Docker containers." }
        if ($RunningContainers -contains $ContainerName) {
            Write-Output "Application is already running at http://localhost:$Port"
            return
        }

        docker rm $ContainerName
        if ($LASTEXITCODE -ne 0) { throw "Could not remove stopped container '$ContainerName'." }
    }

    docker build --tag $ImageName .
    if ($LASTEXITCODE -ne 0) { throw "Docker build failed." }

    docker run --detach --name $ContainerName --env-file .env --publish "${Port}:8000" $ImageName
    if ($LASTEXITCODE -ne 0) { throw "Docker run failed." }

    Write-Output "Application is starting at http://localhost:$Port"
}
finally {
    Pop-Location
}
