@echo off
cd /d "%~dp0"

echo ======================================================== >> bot.log
echo %DATE% %TIME% - Starting Instagram Bot >> bot.log
echo ======================================================== >> bot.log

call .venv\Scripts\activate.bat

:: Run the bot searching for "Artificial Intelligence" and auto-posting
python main.py --topic "Artificial Intelligence" --post >> bot.log 2>&1

echo %DATE% %TIME% - Finished >> bot.log
echo. >> bot.log
