# Debris Deputy

## 1. Hardware Requirements
- Laptop or desktop computer
- USB Webcam
- Minimum 8 GB RAM
- NVIDIA GPU (optional, recommended for faster processing)
- Internet connection

## 2. Software Requirements
- Windows 10 or Windows 11
- Python 3.11
- Visual Studio Code
- MongoDB Community Server
- Google Chrome or any modern web browser
- Cloudflare Tunnel (`cloudflared`)

## 3. Installation

Open the project folder in VS Code and open the terminal.

**Create and activate the virtual environment:**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Install the required libraries:**

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Download the YOLO model:**

```powershell
python download_model.py
```

**Configure the environment file:**

Copy `.env.example` and rename the copy to `.env`. Update the required settings if needed.

## 4. Run the Project

1. Make sure MongoDB is running.
2. Connect the USB webcam.
3. Activate the virtual environment.
4. Run:

```powershell
python run.py
```

5. Open the following address in your browser:

```text
http://127.0.0.1:5000
```

## 5. Temporary Cloudflare Tunnel

To make the local project accessible through a temporary public URL:

Open a **second terminal** while the project is running.

Run:

```powershell
cloudflared tunnel --url http://127.0.0.1:5000
```

Cloudflare will generate a temporary public URL similar to:

```text
https://example.trycloudflare.com
```

Open that URL in a browser to access the application.

**Note:** Keep both terminals running while using the application and tunnel. The temporary URL changes when a new tunnel is started.