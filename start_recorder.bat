@echo off
cd /d "C:\AI Fusion Labs\AI folder from OG Comp\iheart_dev"
REM Log the start time within the batch file
echo Batch script started at %TIME% > batch_run.log

REM Set credentials for local automation (auto-fill GUI login fields)
REM TODO: Update these with your actual iHeart Radio credentials
set IHEART_USERNAME=your_email@domain.com
set IHEART_PASSWORD=yourpassword

REM Execute python with FULL PATH (Python 3.11 for stability)
"C:\Users\AI Fusion Labs\AppData\Local\Programs\Python\Python311\python.exe" iheart_gui.py --auto-schedule > batch_run.log 2>&1

REM Log the end time
echo Batch script finished at %TIME% >> batch_run.log