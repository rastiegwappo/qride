# QRide Driver System

Offline Flask application for Admin, Driver, and Public QR scanning workflows.

## 1) First-time setup (Windows)

Use Python 3.11 to avoid package compatibility issues.

```powershell
cd c:\Users\USER\Desktop\DriveScan
C:\Users\USER\AppData\Local\Programs\Python\Python311\python.exe -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 2) Run the app

```powershell
cd c:\Users\USER\Desktop\DriveScan
.\.venv\Scripts\python.exe app.py
```

Open:
- Desktop: `http://127.0.0.1:5000`
- LAN/Mobile: `http://<your-local-ip>:5000`

## 3) Mobile compatibility (Android + iOS)

- Connect phone and PC to the same WiFi network.
- Use the local IP shown in terminal (example: `http://192.168.x.x:5000`).
- Allow camera permission in browser for QR scanning.
- Recommended browsers:
  - Android: Chrome
  - iOS: Safari

## 4) Default Admin

- Username: `admin`
- Password: `admin123`

Change this in production before deployment.

## 5) PythonAnywhere deployment notes

- Use Python 3.11 virtualenv on PythonAnywhere.
- Install deps in that virtualenv:

```bash
pip install -r /home/<username>/DriveScan/requirements.txt
```

- In your PythonAnywhere web app WSGI file, point to:
  - Project path: `/home/<username>/DriveScan`
  - WSGI callable file: `/home/<username>/DriveScan/wsgi.py`
  - Callable: `application`
- Set a strong `SECRET_KEY` environment variable in PythonAnywhere.
- SQLite DB is created automatically in `instance/qride_driver_system.db`.
