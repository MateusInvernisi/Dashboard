@echo off
setlocal EnableExtensions

REM ===== 0) Ir para a pasta do projeto (onde está este .bat) =====
cd /d "%~dp0"

REM ===== 1) Ativar .venv existente (NÃO cria nem reinstala pacotes) =====
set "VENV_DIR=.venv"
if not exist "%VENV_DIR%\Scripts\python.exe" (
  echo [ERRO] Ambiente virtual "%VENV_DIR%" nao encontrado.
  echo Crie uma vez com:
  echo   python -m venv .venv
  echo   call .venv\Scripts\activate
  echo   pip install --upgrade pip
  echo   pip install -r requirements.txt
  pause
  exit /b 1
)
call "%VENV_DIR%\Scripts\activate"

REM ===== 2) Variaveis de ambiente usadas pelo Streamlit/FE =====
set "API_PORT=8000"
set "API_HOST=127.0.0.1"
set "API_BASE=http://%API_HOST%:%API_PORT%"
set "PYTHONUTF8=1"

REM ===== 3) Subir a API (janela separada, herdando .venv) =====
start "API - Uvicorn" cmd /k ^
 "python -m uvicorn backend.main:app --host %API_HOST% --port %API_PORT% --reload"

REM ===== 4) Subir o Streamlit (outra janela, herdando .venv) =====
start "Dashboard - Streamlit" cmd /k ^
 "streamlit run streamlit\app.py"

endlocal
