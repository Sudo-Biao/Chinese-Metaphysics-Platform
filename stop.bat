@echo off
setlocal
chcp 65001 >nul 2>&1
title Stop BaGua System
call "%~dp0start.bat" stop
endlocal
