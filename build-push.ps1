# ── Thay YOUR_USERNAME bằng Docker Hub username của bạn ──
$USERNAME = "quocan071"

# Cập nhật image names trong docker-compose.yml nếu chưa thay

Write-Host "==> Building images..." -ForegroundColor Cyan
docker compose build
if ($LASTEXITCODE -ne 0) { Write-Host "Build failed" -ForegroundColor Red; exit 1 }

Write-Host "==> Pushing to Docker Hub ($USERNAME)..." -ForegroundColor Cyan
docker compose push
if ($LASTEXITCODE -ne 0) { Write-Host "Push failed" -ForegroundColor Red; exit 1 }

Write-Host ""
Write-Host "Done! Images on Docker Hub:" -ForegroundColor Green
Write-Host "  $USERNAME/portfolio-backend:latest"
Write-Host "  $USERNAME/portfolio-nginx:latest"
Write-Host ""
Write-Host "Deploy tren server:"
Write-Host "  1. Copy docker-compose.yml + .env len server"
Write-Host "  2. docker compose pull && docker compose up -d"
