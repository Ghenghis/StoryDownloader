@echo off
echo ============================================
echo Story Extraction System - Build Script
echo ============================================
echo.

REM Check for .NET SDK
dotnet --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: .NET SDK not found. Please install .NET 6.0 SDK or later.
    echo Download from: https://dotnet.microsoft.com/download
    pause
    exit /b 1
)

echo [1/3] Restoring NuGet packages...
dotnet restore
if errorlevel 1 (
    echo ERROR: Failed to restore packages.
    pause
    exit /b 1
)

echo.
echo [2/3] Building application...
dotnet build --configuration Release
if errorlevel 1 (
    echo ERROR: Build failed.
    pause
    exit /b 1
)

echo.
echo [3/3] Build completed successfully!
echo.
echo Output: bin\Release\net6.0-windows\
echo.
echo To run the application:
echo   dotnet run --configuration Release
echo   OR
echo   bin\Release\net6.0-windows\StoryDownloader.exe
echo.
pause
