# Bekur Bus - copies the latest passenger lists to this computer.
# Runs every 10 minutes (see DEPLOY.md, step 12). If the website is down,
# open the folder "Bekur-Passenger-Lists" on the Desktop and print from there.

$Url   = "https://YOUR-DOMAIN/sync/manifests/"
$Token = "PASTE-SYNC-TOKEN-HERE"

$Dest = Join-Path ([Environment]::GetFolderPath("Desktop")) "Bekur-Passenger-Lists"
$Tmp  = Join-Path $env:TEMP "bekur-manifests.zip"
New-Item -ItemType Directory -Force -Path $Dest | Out-Null

try {
    Invoke-WebRequest -Uri $Url -Headers @{ "X-Sync-Token" = $Token } -OutFile $Tmp -UseBasicParsing -TimeoutSec 60
    Expand-Archive -Path $Tmp -DestinationPath $Dest -Force
    Set-Content -Path (Join-Path $Dest "_last-update.txt") -Value ("Last update: " + (Get-Date -Format "yyyy-MM-dd HH:mm"))
}
catch {
    Add-Content -Path (Join-Path $Dest "_errors.txt") -Value ((Get-Date -Format "yyyy-MM-dd HH:mm") + "  " + $_.Exception.Message)
}
