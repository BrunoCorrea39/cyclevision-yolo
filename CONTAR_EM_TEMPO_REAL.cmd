@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "PDI_PYTHON=%~dp0.venv\Scripts\python.exe"
if exist "%PDI_PYTHON%" goto executar
echo Para preparar o ambiente, execute INSTALAR_DEPENDENCIAS.cmd nesta pasta.
if "%~1"=="" pause
exit /b 1

:executar
"%PDI_PYTHON%" -B "%~dp0acompanhar.py" %*
set "PDI_CODIGO=%errorlevel%"
if not "%PDI_CODIGO%"=="0" if "%~1"=="" pause
exit /b %PDI_CODIGO%
