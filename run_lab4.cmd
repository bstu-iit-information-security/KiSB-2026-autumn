@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "labRoot=%~dp0"
set "labSource=%labRoot%lab4\src\tsevan"
for %%I in ("%labRoot%..\KiSB-extra\build") do set "labBuild=%%~fI"
if not exist "%labBuild%" mkdir "%labBuild%"
if errorlevel 1 exit /b 1
where cl >nul 2>nul
if errorlevel 1 call "D:\CodexTools\VisualStudioBuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
pushd "%labBuild%"
cl /nologo /std:c++17 /O2 /W4 /WX /MT /EHsc /utf-8 "%labSource%\main.cpp" "%labSource%\curve.cpp" "%labSource%\constant_time.cpp" "%labSource%\protocols.cpp" "%labSource%\belt_hash.cpp" /Fe:"%labBuild%\lab4.exe" /link bcrypt.lib
set "labResult=%errorlevel%"
popd
if not "%labResult%"=="0" exit /b %labResult%
"%labBuild%\lab4.exe" %*
exit /b %errorlevel%
