@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "labRoot=%~dp0"
for %%I in ("%labRoot%..\KiSB-extra\build") do set "labBuild=%%~fI"
for %%I in ("%labRoot%..\KiSB-extra\report-data\lab3") do set "labData=%%~fI"
if not exist "%labBuild%" mkdir "%labBuild%"
if errorlevel 1 exit /b 1
if not exist "%labData%" mkdir "%labData%"
if errorlevel 1 exit /b 1
where cl >nul 2>nul
if errorlevel 1 call "D:\CodexTools\VisualStudioBuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
pushd "%labBuild%"
cl /nologo /std:c++17 /O2 /W4 /WX /MT /utf-8 /D_CRT_SECURE_NO_WARNINGS "%labRoot%lab3\src\tsevan\main.cpp" "%labRoot%lab3\src\tsevan\belt.cpp" "%labRoot%lab3\src\tsevan\modes.cpp" /Fe"%labBuild%\lab3.exe"
set "labResult=%errorlevel%"
popd
if not "%labResult%"=="0" exit /b %labResult%
pushd "%labRoot%lab3\src\tsevan"
"%labBuild%\lab3.exe" "%labData%" %*
set "labResult=%errorlevel%"
popd
exit /b %labResult%
