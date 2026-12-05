@echo off
REM Builds dist\MP3DeviceConverter.exe (needs Python installed)
pip install -r requirements-dev.txt
pyinstaller --onefile --windowed --name MP3DeviceConverter mp3_device_converter.py
echo.
echo Now copy ffmpeg.exe (and yt-dlp.exe for links) into the dist folder next to MP3DeviceConverter.exe
pause
