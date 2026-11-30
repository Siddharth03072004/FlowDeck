$ErrorActionPreference = "Stop"
$ContainerName = if ($env:CONTAINER_NAME) { $env:CONTAINER_NAME } else { "pm-app" }
docker stop $ContainerName
if ($LASTEXITCODE -ne 0) { throw "Could not stop container '$ContainerName'." }
