@echo off
echo Installing Flask (first time only)...
pip install -r requirements.txt
echo.
echo Starting the Library Management System...
echo Open http://127.0.0.1:5000 in your browser
python app.py
pause
