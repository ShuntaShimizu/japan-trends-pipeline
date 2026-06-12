$null = [Console]::In.ReadToEnd()

$base = $env:CLAUDE_PROJECT_DIR
if (-not $base) { $base = (Get-Location).Path }
Set-Location $base
Write-Host "=== git status (post-write hook) ==="
git status --short

exit 0
