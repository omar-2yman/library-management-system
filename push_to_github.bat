@echo off
REM Pushes this project to https://github.com/omar-2yman/library-management-system
REM Run it once from inside this folder. Needs Git installed (git-scm.com).
cd /d "%~dp0"

git config user.name >nul 2>&1 || (
  set /p GN=Your name for the commits: 
  call git config --global user.name "%%GN%%"
)
git config user.email >nul 2>&1 || (
  set /p GE=Your GitHub email: 
  call git config --global user.email "%%GE%%"
)

git init
git branch -M main
git add .gitignore requirements.txt run.bat config.py README.md backups
git commit -m "Project setup: library rules (config) and README"
git add business persistence
git commit -m "Business objects from the class diagram and DBMgr persistence tier"
git add controllers
git commit -m "One controller per use case (UC1-UC10) and login"
git add app.py gui
git commit -m "Pages (GUI tier) connected to the controllers"
git add docs
git commit -m "Documentation report, diagram files and screenshots"
git add .
git commit -m "Remaining files"

git remote remove origin >nul 2>&1
git remote add origin https://github.com/omar-2yman/library-management-system.git
git push -u origin main
echo.
echo Done. Open https://github.com/omar-2yman/library-management-system
pause
