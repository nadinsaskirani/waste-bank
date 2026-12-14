@echo off
set MYSQLBIN=C:\laragon\bin\mysql\mysql-8.0.30-winx64\bin
set OUTDIR=C:\laragon\www\waste-bank\backup
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmm"') do set STAMP=%%i
"%MYSQLBIN%\mysqldump.exe" --defaults-extra-file=C:\laragon\backup.cnf --single-transaction --no-tablespaces --routines --triggers --events --result-file="%OUTDIR%\waste_bank_%STAMP%.sql" waste_bank
if errorlevel 1 echo BACKUP FAILED %STAMP% >> "%OUTDIR%\backup_errors.log"
forfiles /p "%OUTDIR%" /m waste_bank_*.sql /d -7 /c "cmd /c del @file"