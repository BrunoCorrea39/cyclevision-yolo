@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "PDI_AMBIENTE=%~dp0.venv"
set "PDI_PYTHON=%~dp0.venv\Scripts\python.exe"
set "PDI_VALIDAR=import sys, sysconfig; sys.exit(0 if sys.version_info[:2] in ((3, 12), (3, 14)) and sysconfig.get_platform() == 'win-amd64' else 1)"

if exist "%PDI_PYTHON%" goto conferir_ambiente
python -c "%PDI_VALIDAR%" >nul 2>&1
if not errorlevel 1 goto criar_com_python
for %%V in (3.14 3.12) do (
    py -%%V -c "%PDI_VALIDAR%" >nul 2>&1
    if not errorlevel 1 (
        set "PDI_VERSAO=%%V"
        goto criar_com_launcher
    )
)
echo Instale o Python 3.14 ou 3.12 para Windows x64 em https://www.python.org/downloads/windows/
echo Habilite o launcher ou adicione o Python ao PATH e abra este instalador novamente.
goto erro

:criar_com_launcher
py -%PDI_VERSAO% -m venv "%PDI_AMBIENTE%"
if errorlevel 1 goto erro
goto conferir_ambiente

:criar_com_python
python -m venv "%PDI_AMBIENTE%"
if errorlevel 1 goto erro

:conferir_ambiente
"%PDI_PYTHON%" -c "%PDI_VALIDAR%"
if not errorlevel 1 goto instalar
echo A pasta .venv existente precisa usar Python 3.14 ou 3.12 para Windows x64.
echo Renomeie a pasta .venv para preservar o ambiente anterior e execute este instalador novamente.
goto erro

:instalar
"%PDI_PYTHON%" -m pip install --prefer-binary -r "%~dp0requirements.txt"
if errorlevel 1 goto erro
"%PDI_PYTHON%" -m pip check
if errorlevel 1 goto erro
echo Ambiente pronto. Execute CONTAR_EM_TEMPO_REAL.cmd.
if "%~1"=="" pause
exit /b 0

:erro
echo O preparo do ambiente falhou. Consulte as mensagens acima.
if "%~1"=="" pause
exit /b 1
