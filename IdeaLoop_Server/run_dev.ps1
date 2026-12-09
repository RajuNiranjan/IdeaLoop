param(
    [switch]$Local,
    [switch]$Seed,
    [switch]$Detached
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if ($Local) {
    Write-Host "Starting IdeaLoop AI Backend locally via .venv uvicorn..." -ForegroundColor Cyan
    & .\.venv\Scripts\alembic.exe upgrade head
    if ($Seed) {
        & .\.venv\Scripts\python.exe -m scripts.seed_data
    }
    & .\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
    exit $LASTEXITCODE
}

Write-Host "Starting IdeaLoop AI Backend + PostgreSQL (pgvector) via Docker Compose..." -ForegroundColor Cyan
if ($Detached) {
    docker compose up -d --build
    if ($Seed) {
        docker compose exec -T api python -m scripts.seed_data
    }
    Write-Host "Backend running at http://localhost:8000 (Swagger: http://localhost:8000/docs)" -ForegroundColor Green
} else {
    docker compose up --build
}
