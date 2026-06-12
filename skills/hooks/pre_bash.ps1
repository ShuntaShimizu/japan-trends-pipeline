[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::InputEncoding  = [System.Text.Encoding]::UTF8

$raw = [Console]::In.ReadToEnd()
try {
    $data = $raw | ConvertFrom-Json
    $command = $data.tool_input.command
} catch {
    exit 0
}

if ([string]::IsNullOrEmpty($command)) { exit 0 }
if ($command.Length -gt 1000) { exit 0 }

$base = $env:CLAUDE_PROJECT_DIR
if (-not $base) { $base = (Get-Location).Path }

if ($command -match "fetch_trends") {
    Get-Content "$base\skills\fetch_trends.md" -Encoding UTF8 -Raw
} elseif ($command -match "analyze_trends") {
    Get-Content "$base\skills\analyze_trends.md" -Encoding UTF8 -Raw
} elseif ($command -match "git ") {
    Get-Content "$base\skills\git_workflow.md" -Encoding UTF8 -Raw
}

exit 0
