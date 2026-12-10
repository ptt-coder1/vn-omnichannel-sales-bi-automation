@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"

REM ===========================================================================
REM run_daily_job.bat - Pipeline Tu Dong Hang Ngay (Windows Task Scheduler)
REM ===========================================================================
set "PROJECT_DIR=d:\tam\sales_vn_pipeline"
set "PY=C:\Users\ASUS\AppData\Local\Programs\Python\Python314\python.exe"
set "LOG_DIR=%PROJECT_DIR%\logs"

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

for /f %%I in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HHmmss"') do set "TS=%%I"
set "LOG_FILE=%LOG_DIR%\daily_job_%TS%.log"
set "DATE_ARG="
if not "%~1"=="" set "DATE_ARG=--date %~1"

cd /d "%PROJECT_DIR%"

echo =========================================================================== > "%LOG_FILE%"
echo [%date% %time%] START Daily Sales Automation Pipeline >> "%LOG_FILE%"
echo Log file: %LOG_FILE% >> "%LOG_FILE%"
echo =========================================================================== >> "%LOG_FILE%"

echo. >> "%LOG_FILE%"
echo [STEP 1/6] Generating daily Vietnamese raw CSV... >> "%LOG_FILE%"
"%PY%" scripts\02_generate_sales_data.py --mode daily %DATE_ARG% >> "%LOG_FILE%" 2>&1
if errorlevel 1 goto :FAIL

echo. >> "%LOG_FILE%"
echo [STEP 2/6] Incremental load into PostgreSQL 18 + rebuild staging and mart... >> "%LOG_FILE%"
"%PY%" scripts\03_run_pipeline_to_postgres.py >> "%LOG_FILE%" 2>&1
if errorlevel 1 goto :FAIL

echo. >> "%LOG_FILE%"
echo [STEP 3/6] Running 5 Pre-BI Validation Gates... >> "%LOG_FILE%"
"%PY%" scripts\03b_validate_before_bi.py >> "%LOG_FILE%" 2>&1
if errorlevel 1 goto :FAIL_QA

echo. >> "%LOG_FILE%"
echo [STEP 4/6] Refreshing AI analytical JSON summary... >> "%LOG_FILE%"
"%PY%" scripts\04_ai_insight_analyzer.py >> "%LOG_FILE%" 2>&1
if errorlevel 1 goto :FAIL

echo. >> "%LOG_FILE%"
echo [STEP 5/6] Regenerating 16:9 interactive AI Dashboard Advisor web page... >> "%LOG_FILE%"
"%PY%" scripts\05_generate_ai_dashboard_web.py >> "%LOG_FILE%" 2>&1
if errorlevel 1 goto :FAIL

echo. >> "%LOG_FILE%"
echo [STEP 6/6] Notifying Microsoft Power Automate Cloud (Webhook)... >> "%LOG_FILE%"
"%PY%" scripts\07_notify_power_automate.py --status PASS >> "%LOG_FILE%" 2>&1

echo. >> "%LOG_FILE%"
echo =========================================================================== >> "%LOG_FILE%"
echo [%date% %time%] SUCCESS! Pipeline + 5 QA Gates + Web Advisor + Cloud Notifier done. >> "%LOG_FILE%"
echo =========================================================================== >> "%LOG_FILE%"
copy /Y "%LOG_FILE%" "%LOG_DIR%\last_run.log" >nul
type "%LOG_FILE%"
exit /b 0

:FAIL_QA
echo [ALERT] Pre-BI Validation Gate FAILED! Halting before Power BI / AI update. >> "%LOG_FILE%"
"%PY%" scripts\07_notify_power_automate.py --status FAIL --message "Pre-BI Validation Gate FAILED - Da chan refresh Power BI Service!" >> "%LOG_FILE%" 2>&1
copy /Y "%LOG_FILE%" "%LOG_DIR%\last_run.log" >nul
type "%LOG_FILE%"
exit /b 1

:FAIL
echo [ERROR] Pipeline stopped due to an error. Check log above! >> "%LOG_FILE%"
"%PY%" scripts\07_notify_power_automate.py --status FAIL --message "Loi he thong khi chay pipeline ETL PostgreSQL!" >> "%LOG_FILE%" 2>&1
copy /Y "%LOG_FILE%" "%LOG_DIR%\last_run.log" >nul
type "%LOG_FILE%"
exit /b 1
