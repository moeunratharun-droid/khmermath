# KhmerMath Backend Setup Guide

This FastAPI backend powers the **KhmerMath** math solver. Follow the steps below to create a Python virtual environment, install dependencies, and run the local server.

## Prerequisites
- Python 3.10+ installed on your machine (`python --version` or `py --version`)

## 1. Create a Virtual Environment

Open a terminal inside the `backend/` folder:

```bash
cd backend
```

### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> If PowerShell blocks script execution, run this once for your user account:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### Windows (Command Prompt)
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 2. Install Dependencies

With the virtual environment activated (you should see `(.venv)` in your prompt):

```bash
pip install -r requirements.txt
```

## 3. Run the FastAPI Server

Start the development server on port `8000`:

```bash
uvicorn app.main:app --reload --port 8000
```

## 4. Verify the Health Endpoint

Open your browser or run `curl`:

```bash
curl http://localhost:8000/api/health
```

Expected response:

```json
{"status":"ok","message":"KhmerMath backend ready"}
```
