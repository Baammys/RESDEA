@echo off
set SCRIPT="%TEMP%\%RANDOM%-%RANDOM%.vbs"
echo Set oWS = WScript.CreateObject("WScript.Shell") >> %SCRIPT%
echo sLinkFile = oWS.SpecialFolders("Desktop") ^& "\RESDEA.lnk" >> %SCRIPT%
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> %SCRIPT%
if exist "%~dp0RESDEA.exe" (
    echo oLink.TargetPath = "%~dp0RESDEA.exe" >> %SCRIPT%
) else if exist "%~dp0run_resdea.bat" (
    echo oLink.TargetPath = "%~dp0run_resdea.bat" >> %SCRIPT%
) else (
    echo oLink.TargetPath = "%~dp0RESDEA.bat" >> %SCRIPT%
)
echo oLink.WorkingDirectory = "%~dp0" >> %SCRIPT%
echo oLink.IconLocation = "%~dp0sparrow.ico,0" >> %SCRIPT%
echo oLink.Description = "RESDEA - Health Informatics & Reporting Platform" >> %SCRIPT%
echo oLink.Save >> %SCRIPT%
cscript /nologo %SCRIPT%
del %SCRIPT%
echo.
echo ========================================================
echo    RESDEA Desktop Shortcut created successfully!
echo    You can now launch RESDEA using the Sparrow icon
echo    directly from your Windows Desktop.
echo ========================================================
echo.
pause
