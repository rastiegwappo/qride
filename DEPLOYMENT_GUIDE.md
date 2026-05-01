# PythonAnywhere Deployment Guide

## Prerequisites
- PythonAnywhere account (free tier works)
- Your project files ready for upload

---

## Step 1: Upload Files

1. **Log in** to [PythonAnywhere](https://www.pythonanywhere.com/)
2. Go to **Files** tab → **Upload a file**
3. Upload these files to your home directory (`/home/yourusername/`):

```
app.py
wsgi.py
requirements.txt
```

4. Create folder `app/` and upload contents of `app/` folder:
   - `__init__.py`
   - `models.py`
   - `routes.py`
   - `static/` (entire folder)
   - `templates/` (entire folder)

---

## Step 2: Set Up Virtual Environment

1. Go to **Consoles** tab → **Start a new console** → **bash**
2. Create virtual environment:
   ```bash
   mkvirtualenv --python=3.11 drivescan
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## Step 3: Configure Web App

1. Go to **Web** tab → **Add a new web app**
2. Choose **Manual configuration** → **Python 3.11**
3. Edit configuration:

**WSGI configuration file** (click the link):
```python
import os
import sys

# Add your project path
path = '/home/yourusername/'
if path not in sys.path:
    sys.path.insert(0, path)

from app import app as application
```

**Virtual environment**: Select `drivescan`

---

## Step 4: Database Setup

1. In the bash console, initialize the database:
   ```bash
   cd ~
   python -c "from app import create_app; from app.models import db; app = create_app(); app.app_context().push(); db.create_all(); print('Database created!')"
   ```

---

## Step 5: Security Headers (Optional)

In the **Web** tab, under **Static files**, add these headers:

| URL | Directory |
|-----|-----------|
| /static/ (/) | /home/yourusername/app/static |

> Note: PythonAnywhere provides free HTTPS. Enable it in the **Web** tab under "HTTPS".

---

## Step 6: Mobile Camera Access

For mobile QR scanning to work, you need **HTTPS**:

1. PythonAnywhere provides automatic HTTPS: `https://yourusername.pythonanywhere.com`
2. The scanner will work on mobile when accessed via this HTTPS URL

---

## Step 7: Test Deployment

1. Click **Reload** button in **Web** tab
2. Visit `https://yourusername.pythonanywhere.com`
3. Test:
   - Admin login: `admin` / `admin123`
   - Driver registration
   - QR code generation (after admin approves driver)

---

## Default Credentials

| Role | Username | Password |
|------|-----------|----------|
| Admin | `admin` | `admin123` |

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| 500 Error | Check **Error log** in Web tab |
| Database not found | Run database initialization again |
| Static files not loading | Verify static file mappings in Web tab |
| Camera blocked on mobile | Ensure using HTTPS URL (not HTTP) |

---

## Files Structure on PythonAnywhere

```
/home/yourusername/
├── app.py
├── wsgi.py
├── requirements.txt
└── app/
    ├── __init__.py
    ├── models.py
    ├── routes.py
    ├── static/
    │   ├── audio/
    │   ├── css/
    │   ├── img/
    │   ├── js/
    │   ├── qr_codes/
    │   └── vendor/
    └── templates/
        ├── 404.html
        ├── 500.html
        ├── admin_dashboard.html
        ├── admin_login.html
        ├── base.html
        ├── driver_dashboard.html
        ├── driver_login.html
        ├── driver_register.html
        ├── edit_driver.html
        ├── index.html
        ├── scanner.html
        └── scan_history.html
```