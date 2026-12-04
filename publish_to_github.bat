@echo off
setlocal EnableExtensions
cd /d "%~dp0"

where git >nul 2>nul
if errorlevel 1 (
  echo Git is not installed. Install Git for Windows first.
  pause
  exit /b 1
)

set "REPO=https://github.com/lokeshpandiit/Jarvis-PC.git"
set "TMP=%TEMP%\JARVIS-PC-publish-%RANDOM%-%RANDOM%"

echo Cloning the separate JARVIS-PC repository...
git clone "%REPO%" "%TMP%"
if errorlevel 1 (
  echo Clone failed. Check internet access and GitHub sign-in/permissions.
  pause
  exit /b 1
)

echo Copying project source (build folders and virtual environments are excluded)...
robocopy "%~dp0" "%TMP%" /E /XD .git .venv __pycache__ dist build /XF *.pyc
if errorlevel 8 (
  echo File copy failed.
  pause
  exit /b 1
)

pushd "%TMP%"
git add -A
git diff --cached --quiet
if not errorlevel 1 (
  echo GitHub already contains the same source. No new commit needed.
  popd
  pause
  exit /b 0
)

git config user.name "JARVIS PRO Publisher"
git config user.email "jarvis-pro@users.noreply.github.com"
git commit -m "Add JARVIS PRO Windows desktop assistant"
if errorlevel 1 (
  echo Commit failed.
  popd
  pause
  exit /b 1
)

git branch -M main
git push -u origin main
if errorlevel 1 (
  echo Push failed. Confirm that your GitHub account has write access.
  popd
  pause
  exit /b 1
)

echo JARVIS PRO source uploaded successfully to GitHub.
popd
pause
