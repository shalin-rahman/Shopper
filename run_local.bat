@echo off
rem Local dev run: API on 8000, web on 4200, POS on emulator leen_test, each in its own window.
rem Uses only the scratch database shopper_verify. Set any variable below before running to override it.
setlocal EnableDelayedExpansion
set "ROOT=%~dp0"
set "SDK=%LOCALAPPDATA%\Android\Sdk"
set "PATH=%SDK%\platform-tools;%PATH%"
set "AVD=leen_test"
set "DEVICE=emulator-5554"

echo Stopping earlier instances...
rem Match the shells this script starts by command line; a title match would hit Windows Terminal itself.
powershell -NoProfile -Command "$m='uvicorn.run','ng serve --port 4200','flutter run -d %DEVICE%'; Get-CimInstance Win32_Process -Filter \"Name='cmd.exe'\" | Where-Object { $c=$_.CommandLine; $c -and ($m | Where-Object { $c.Contains($_) }) } | ForEach-Object { taskkill /F /T /PID $_.ProcessId }" >nul 2>&1
rem Only a Python or Node server on 8000 or 4200 is stopped; anything else there makes the start fail visibly.
powershell -NoProfile -Command "Get-NetTCPConnection -State Listen -LocalPort 8000,4200 -ErrorAction SilentlyContinue | ForEach-Object { Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue } | Where-Object { $_.Name -in 'python','node' } | ForEach-Object { taskkill /F /T /PID $_.Id }" >nul 2>&1
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='dart.exe'\" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains('flutter_tools.snapshot\" run -d %DEVICE% --dart-define=SHOPPER_API_URL') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>&1

if not defined DATABASE_URL set "DATABASE_URL=postgresql://shopper_verify_app:verify_app_local@localhost/shopper_verify"
if not defined MIGRATE_DATABASE_URL set "MIGRATE_DATABASE_URL=postgresql://postgres:postgres@localhost/shopper_verify"
rem This script can delete shops, so it refuses any database but the scratch one.
for %%v in (DATABASE_URL MIGRATE_DATABASE_URL) do call :checkdb %%v || exit /b 1
rem Stops the Angular CLI from waiting on its usage-data question.
if not defined NG_CLI_ANALYTICS set "NG_CLI_ANALYTICS=false"
if not defined ALLOW_TENANT_OVERRIDE set "ALLOW_TENANT_OVERRIDE=true"
if not defined JWT_SECRET_KEY for /f "delims=" %%s in ('python -c "import secrets;print(secrets.token_hex(32))"') do set "JWT_SECRET_KEY=%%s"
if not defined SUPERUSER_USERNAME set "SUPERUSER_USERNAME=owner"
rem A new password on each run, shown at the end, unless you set the hash of your own.
set "OWNER_PASSWORD=your own"
if not defined SUPERUSER_PASSWORD_HASH for /f "tokens=1,2" %%a in ('python -c "import bcrypt,secrets;p=secrets.token_hex(6);print(p,bcrypt.hashpw(p.encode(),bcrypt.gensalt()).decode())"') do (
  set "OWNER_PASSWORD=%%a"
  set "SUPERUSER_PASSWORD_HASH=%%b"
)

echo Starting API on http://127.0.0.1:8000 ...
rem An empty REDIS_URL turns Redis off; cmd cannot set an empty value, so Python sets it.
start "Shopper API" /d "%ROOT%apps\api" cmd /k python -c "import os,uvicorn; os.environ.setdefault('REDIS_URL',''); uvicorn.run('main:app',host='127.0.0.1',port=8000)"

echo Starting web on http://localhost:4200 ...
start "Shopper Web" /d "%ROOT%apps\shopper-web" cmd /k npx ng serve --port 4200

adb devices | findstr /b /c:"%DEVICE%" >nul
if errorlevel 1 (
  echo Starting emulator %AVD% ...
  start "" "%SDK%\emulator\emulator.exe" -avd %AVD%
)
echo Waiting for %DEVICE% to finish booting...
set /a TRIES=0
:waitboot
set "BOOT="
for /f "delims=" %%b in ('adb -s %DEVICE% shell getprop sys.boot_completed 2^>nul') do set "BOOT=%%b"
if not "%BOOT%"=="1" (
  set /a TRIES+=1
  if !TRIES! geq 100 (
    echo %DEVICE% did not boot in 5 minutes. API and web are running; start the POS by hand.
    endlocal
    exit /b 1
  )
  ping -n 4 127.0.0.1 >nul
  goto waitboot
)

rem The API maps only localhost hosts to a shop in dev, so the app calls 127.0.0.1 and adb forwards it.
adb -s %DEVICE% reverse tcp:8000 tcp:8000 >nul
echo Starting POS app on %DEVICE% ...
start "Shopper POS" /d "%ROOT%shopper-mobile" cmd /k flutter run -d %DEVICE% --dart-define=SHOPPER_API_URL=http://127.0.0.1:8000

echo.
echo API  : http://127.0.0.1:8000/docs
echo Web  : http://localhost:4200  (owner: tick "platform owner", user %SUPERUSER_USERNAME%, password: %OWNER_PASSWORD%)
echo POS  : leave the shop code empty to sign in as owner and pick a shop
endlocal
exit /b 0

:checkdb
python -c "import os,sys,urllib.parse as u; sys.exit(u.urlparse(os.environ[sys.argv[1]]).path not in ['/shopper_verify'])" %1
if errorlevel 1 (
  echo %1 must point at the scratch database shopper_verify. Stopping.
  exit /b 1
)
exit /b 0
