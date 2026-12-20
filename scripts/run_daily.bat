@echo off
setlocal
chcp 65001 >nul
cd /d C:\projects\math-quest
set "LOG=scripts\daily_log.txt"

echo ==================================================>> "%LOG%"
echo [START] %date% %time%>> "%LOG%"

git checkout main >> "%LOG%" 2>&1
git pull origin main >> "%LOG%" 2>&1

rem Pass the prompt via stdin to avoid claude.cmd newline-argument bug; skip permission prompts so it never waits.
type scripts\daily_prompt.txt | claude -p --dangerously-skip-permissions >> "%LOG%" 2>&1
set "RC=%ERRORLEVEL%"

echo [END] %date% %time% (exit code %RC%)>> "%LOG%"
endlocal & exit /b %RC%
