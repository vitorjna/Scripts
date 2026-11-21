@echo off
setlocal
cd /d "%~dp0"

echo ===================================================
echo Cleaning cache and temporary files...
echo ===================================================
echo.

:: Remove temporary directories (Python bytecode cache, test runner caches)
for /f "delims=" %%d in ('dir /s /b /ad __pycache__ .pytest_cache .mypy_cache .ruff_cache 2^>nul') do (
    if exist "%%d" (
        echo Removing directory: %%d
        rd /s /q "%%d"
    )
)

:: Remove stray compiled Python files and temporary files
echo Removing temporary and stray bytecode files...
del /s /q /f *.pyc *.pyo *.tmp *.temp .coverage 2>nul
del /s /q /f /a:h Thumbs.db .DS_Store 2>nul
del /s /q /f Thumbs.db .DS_Store 2>nul

echo.
echo Cleanup complete.
echo ===================================================

:: Pause when run interactively, skip if -y or /y passed
if /i "%~1"=="/y" goto :eof
if /i "%~1"=="-y" goto :eof
pause
