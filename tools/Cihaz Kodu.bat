@echo off
rem Vendor activation code tool (never given to customers).
set PYW=%USERPROFILE%\miniconda3\envs\cv\pythonw.exe
if not exist "%PYW%" set PYW=pythonw
start "" "%PYW%" "%~dp0activation_codes.py"
