
@echo off
title XRE Launcher

cd /d D:\XRE

set PYTHONPATH=D:\XRE\src

py -m xre.gui

echo.
echo XRE has stopped or an error occurred.
pause
