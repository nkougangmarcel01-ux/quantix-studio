# Demarre la passerelle LiteLLM locale (port 4000) si elle ne tourne pas deja.
# Usage : clic droit > Executer avec PowerShell, ou :
#   powershell -ExecutionPolicy Bypass -File scripts\demarrer_passerelle.ps1

$ErrorActionPreference = "Stop"
$racine = Split-Path -Parent $PSScriptRoot
$port = 4000

# Deja en ecoute ? On ne lance pas de deuxieme instance (le port serait pris).
$ecoute = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
if ($ecoute) {
    Write-Host "Passerelle deja active sur le port $port." -ForegroundColor Green
    exit 0
}

$sortie = Join-Path $racine "06-travail\blender_setup\passerelle.out"
$erreur = Join-Path $racine "06-travail\blender_setup\passerelle.err"

Start-Process -FilePath "py" `
    -ArgumentList @("-3.12", (Join-Path $racine "src\passerelle.py"), "--port", "$port") `
    -WorkingDirectory $racine `
    -WindowStyle Hidden `
    -RedirectStandardOutput $sortie `
    -RedirectStandardError $erreur

Start-Sleep -Seconds 12

$ecoute = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
if ($ecoute) {
    Write-Host "Passerelle demarree : http://127.0.0.1:$port/v1" -ForegroundColor Green
    try {
        $modeles = Invoke-RestMethod "http://127.0.0.1:$port/v1/models"
        Write-Host ("Alias disponibles : " + (($modeles.data | ForEach-Object { $_.id }) -join ", "))
    } catch {
        Write-Host "La passerelle repond mais /v1/models a echoue." -ForegroundColor Yellow
    }
} else {
    Write-Host "Echec du demarrage. Derniere erreur :" -ForegroundColor Red
    Get-Content $erreur -Tail 15 -ErrorAction SilentlyContinue
    exit 1
}
