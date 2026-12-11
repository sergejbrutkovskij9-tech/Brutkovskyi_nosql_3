@echo off
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

set PY=
if exist "%USERPROFILE%\anaconda3\python.exe" set PY="%USERPROFILE%\anaconda3\python.exe"
if not defined PY if exist "%USERPROFILE%\miniconda3\python.exe" set PY="%USERPROFILE%\miniconda3\python.exe"
if not defined PY set PY=py

if not exist "ml-1m\ratings.dat" goto nodata

rem --- .env with Neo4j password ---
if exist ".env" goto haveenv
echo.
echo File .env not found.
echo Type the password of your Neo4j instance (movielens) and press Enter:
set /p NPASS=
if "%NPASS%"=="" goto noenv
>".env" echo NEO4J_URI=bolt://localhost:7687
>>".env" echo NEO4J_USER=neo4j
>>".env" echo NEO4J_PASSWORD=%NPASS%
:haveenv

if not exist logs mkdir logs
if exist ".venv\Scripts\python.exe" goto havevenv
echo Creating virtual environment .venv ...
%PY% -m venv .venv
:havevenv
set VPY=".venv\Scripts\python.exe"

echo [0/6] Installing packages...
%VPY% -m pip install -q --upgrade pip > logs\00_install.txt 2>&1
%VPY% -m pip install -r requirements.txt >> logs\00_install.txt 2>&1
if errorlevel 1 goto fail

echo [1/6] convert.py (.dat to .csv)...
%VPY% convert.py > logs\01_convert.txt 2>&1
if errorlevel 1 goto fail

echo [2/6] part2_load.cypher (loading 1M ratings, 5-15 min)...
%VPY% run_queries.py queries\part2_load.cypher > logs\console_part2.txt 2>&1
if errorlevel 1 goto fail

echo [3/6] part3.cypher ...
%VPY% run_queries.py queries\part3.cypher > logs\console_part3.txt 2>&1
if errorlevel 1 goto fail

echo [4/6] part4_supernodes.cypher ...
%VPY% run_queries.py queries\part4_supernodes.cypher > logs\console_part4.txt 2>&1
if errorlevel 1 goto fail

echo [5/6] part5_gds.cypher (GDS algorithms, several minutes)...
%VPY% run_queries.py queries\part5_gds.cypher > logs\console_part5.txt 2>&1
if errorlevel 1 goto fail

echo [6/6] gds_report.py (pictures)...
%VPY% gds_report.py > logs\console_report.txt 2>&1

echo.
echo Done. Results are in logs, results and screenshots folders.
pause
exit /b

:fail
echo.
echo ERROR on this step. Look at the last file in the logs folder.
pause
exit /b

:nodata
echo Folder ml-1m with movies.dat, users.dat, ratings.dat not found here.
echo Unzip ml-1m.zip into this folder.
pause
exit /b

:noenv
echo Password is empty. Run run_all.bat again.
pause
