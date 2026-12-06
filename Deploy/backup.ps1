# Script de Backup Automatizado do Banco SQLite no Windows (PowerShell)
param (
    [string]$DbPath = "..\instance\minha_estante.db",
    [string]$BackupDir = "..\backups"
)

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
if (!(Test-Path $BackupDir)) {
    New-Item -ItemType Directory -Path $BackupDir | Out-Null
}

$DestFile = Join-Path $BackupDir "minha_estante_$Timestamp.db"

if (Test-Path $DbPath) {
    Copy-Item -Path $DbPath -Destination $DestFile
    Write-Host "[OK] Backup gerado em: $DestFile" -ForegroundColor Green

    # Remover arquivos com mais de 7 dias
    Get-ChildItem -Path $BackupDir -Filter "*.db" | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-7) } | Remove-Item -Force
    Write-Host "[OK] Politica de retencao aplicada (7 dias)." -ForegroundColor Cyan
} else {
    Write-Host "[AVISO] Banco de dados nao encontrado em $DbPath" -ForegroundColor Yellow
}
