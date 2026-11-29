@echo off
rem Sobe o site do Validador de CPF e CNPJ em http://127.0.0.1:8000/
cd /d "%~dp0"
python servidor.py %*
pause
