@echo off
cd /d %~dp0

python fetch_trends.py >> trends_data\log.txt 2>&1
if %ERRORLEVEL% neq 0 (
    powershell -NoProfile -Command "Add-Content error_log.txt (\"[{0}] fetch_trends.py failed with exit code 1\" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))"
    goto :eof
)

python analyze_trends.py >> trends_data\log.txt 2>&1
if %ERRORLEVEL% neq 0 (
    powershell -NoProfile -Command "Add-Content error_log.txt (\"[{0}] analyze_trends.py failed with exit code 1\" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))"
    goto :eof
)

python generate_post.py >> trends_data\log.txt 2>&1
if %ERRORLEVEL% neq 0 (
    powershell -NoProfile -Command "Add-Content error_log.txt (\"[{0}] generate_post.py failed with exit code 1\" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))"
)
