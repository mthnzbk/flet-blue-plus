param(
    [Parameter(Mandatory = $false)]
    [string]$RepoName = "flet-blue-plus",

    [Parameter(Mandatory = $false)]
    [string]$Version = "0.1.0",

    [Parameter(Mandatory = $false)]
    [switch]$CreateTag
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

if (-not (Test-Path ".git")) {
    git init -b main
}

git add .
git commit -m "feat: initial flet-blue-plus extension with PyPI automation"

if (Get-Command gh -ErrorAction SilentlyContinue) {
    gh repo create $RepoName --public --source=. --remote=origin --push
} else {
    Write-Host "GitHub CLI (gh) bulunamadı. GitHub'da '$RepoName' adında boş bir public repo açıp şu komutları çalıştırın:" -ForegroundColor Yellow
    Write-Host "  git remote add origin https://github.com/<KULLANICI_ADINIZ>/$RepoName.git"
    Write-Host "  git push -u origin main"
    exit 0
}

if ($CreateTag) {
    git tag "v$Version"
    git push origin "v$Version"
    Write-Host "v$Version etiketi gönderildi — GitHub Actions PyPI yayınını başlatacak." -ForegroundColor Green
}
