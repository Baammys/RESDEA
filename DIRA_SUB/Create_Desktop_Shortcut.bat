@echo off
set SCRIPT="%TEMP%\%RANDOM%-%RANDOM%.vbs"
echo Set oWS = WScript.CreateObject("WScript.Shell") >> %SCRIPT%
echo sLinkFile = oWS.SpecialFolders("Desktop") ^& "\DIRA_SUB.lnk" >> %SCRIPT%
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> %SCRIPT%
if exist "%~dp0DIRA_SUB.exe" (
    echo oLink.TargetPath = "%~dp0DIRA_SUB.exe" >> %SCRIPT%
) else (
    echo oLink.TargetPath = "%~dp0run_dira_sub.bat" >> %SCRIPT%
)
echo oLink.WorkingDirectory = "%~dp0" >> %SCRIPT%
echo oLink.IconLocation = "%~dp0sparrow.ico,0" >> %SCRIPT%
echo oLink.Description = "DIRA_SUB - Health Facility MSF & DPT Summarizer" >> %SCRIPT%
echo oLink.Save >> %SCRIPT%
cscript /nologo %SCRIPT%
del %SCRIPT%
echo.
echo ========================================================
echo    DIRA_SUB Desktop Shortcut created successfully!
echo    You can now launch DIRA_SUB using the Sparrow icon
echo    directly from your Windows Desktop.
echo ========================================================
echo.
pause
