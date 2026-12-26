# Stop and remove the app container
$Id = docker ps -aq --filter 'name=^pm-mvp$'
if ($Id) {
    docker rm -f pm-mvp *> $null
    Write-Host "Stopped pm-mvp"
} else {
    Write-Host "pm-mvp is not running"
}
