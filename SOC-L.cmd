@echo off
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0scripts\SOCL.cmd"
exit /b %errorlevel%
