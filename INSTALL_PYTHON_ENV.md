# Python Environment & Database Driver Installation Guide

This guide provides complete, step-by-step instructions for installing Python, setting up a virtual environment, and installing all database drivers required by the Database Performance Testing Tool.

---

## Table of Contents

1. [Python Installation](#1-python-installation)
2. [Virtual Environment Setup](#2-virtual-environment-setup)
3. [Installing Python Modules](#3-installing-python-modules)
4. [Database Driver Details](#4-database-driver-details)
5. [Verification & Troubleshooting](#5-verification--troubleshooting)

---

## 1. Python Installation

The tool requires **Python 3.10 or higher** (required by the `Faker` dependency; Python 3.13 is fully supported and recommended). It also requires **Tkinter** for running the Graphical User Interface (GUI).

### Ubuntu / Debian
```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv python3-tk
```

### RHEL / CentOS / Rocky Linux / Fedora
```bash
sudo dnf install -y python3 python3-pip python3-tkinter
```

### macOS
You can install Python via the [official Python downloads](https://www.python.org/downloads/) or using Homebrew:
```bash
brew install python
# Homebrew automatically includes Tkinter with Python, but if needed:
brew install python-tk
```

### Windows
1. Download the installer from the [official Python downloads page](https://www.python.org/downloads/windows/).
2. Run the installer and **MUST** check the box that says **"Add Python to PATH"** before clicking install.
3. Choose the **Customize installation** option and ensure **pip** and **tcl/tk and IDLE** are checked.

---

## 2. Virtual Environment Setup

A virtual environment isolations dependencies for this project, avoiding conflicts with system-level packages.

### Step 1: Create the Virtual Environment

Navigate to the project root directory and run:

**Linux / macOS:**
```bash
python3 -m venv .venv
```

**Windows:**
```cmd
python -m venv .venv
```

### Step 2: Activate the Virtual Environment

Before installing dependencies or running the tool, you must activate the virtual environment.

**Linux / macOS:**
```bash
source .venv/bin/activate
```

**Windows (Command Prompt):**
```cmd
.venv\Scripts\activate.bat
```

**Windows (PowerShell):**
```powershell
.venv\Scripts\Activate.ps1
```

Once activated, your terminal prompt will be prefixed with `(.venv)`.

---

## 3. Installing Python Modules

With the virtual environment activated, upgrade `pip` and install the modules listed in `requirements.txt`:

```bash
# Upgrade pip to the latest version
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

### Required Modules Installed
- `oracledb` (>= 26.1.0) — Oracle Database interface
- `psycopg2-binary` (>= 2.9.13) — PostgreSQL Database adapter
- `ibm_db` (>= 3.3.0) — IBM DB2 native Database interface
- `Faker` (>= 40.54.0) — Realistic mock data generation
- `python-dateutil` (>= 4.0.0) — Date and time parsing utility

---

## 4. Database Driver Details

Unlike many enterprise setups, this tool is designed to run with minimal external setup. Here is how each database driver works:

### Oracle Database (`oracledb`)
The tool uses the modern **python-oracledb** driver. By default, it operates in **Thin Mode**, which:
- Is a 100% pure Python implementation.
- **Does NOT** require Oracle Instant Client or any native Oracle libraries.
- Works immediately on any operating system after `pip install`.
- Connects using standard TCP/IP.

### PostgreSQL (`psycopg2-binary`)
We use the pre-compiled binary package (`psycopg2-binary`):
- Includes its own pre-compiled static copy of `libpq` (the PostgreSQL C client library).
- **Does NOT** require system-level PostgreSQL development headers or compilers to install.
- Recommended for development and production testing workloads on standard systems.

### IBM DB2 (`ibm_db`)
The tool uses the native, official IBM DB2 Python extension (`ibm_db` and `ibm_db_dbi` wrapper):
- **NO Java Runtime Environment (JRE) or JDBC driver is required** (disregard obsolete references to `JayDeBeApi` or `db2jcc4.jar`).
- `pip install ibm_db` automatically downloads and unpacks the lightweight IBM Data Server Driver Package (`clidriver`) inside the package folder.
- *Linux Prerequisites*: Ensure you have basic development tools installed if compiling any underlying wrappers:
  - Ubuntu/Debian: `sudo apt install build-essential python3-dev`
  - RHEL/CentOS: `sudo dnf groupinstall "Development Tools" python3-devel`
- *Security/TLS*: Supports secure TLS 1.2+ connections directly. If your database uses a custom SSL/TLS certificate, place your certificate in a secure location and add security parameters to the connection string (e.g., `SECURITY=SSL;SSLServerCertificate=/path/to/cert.pem`).

---

## 5. Verification & Troubleshooting

### Verify Imports
To verify that all database drivers and modules are correctly installed and available in your environment, run:

```bash
python -c "import oracledb, psycopg2, ibm_db, faker, dateutil; print('✅ All modules imported successfully!')"
```

### Verify Tkinter (GUI)
To verify that Tkinter is installed and can open windows, run:

```bash
python -c "import tkinter; print('✅ Tkinter is installed!')"
```

If this fails, refer to the [Python Installation](#1-python-installation) section for your specific operating system to install the appropriate OS-level Tkinter packages.

### DB2 clidriver Library Load Errors (Linux)
On some Linux environments, you might get a loader error such as:
`ImportError: libxml2.so.2: cannot open shared object file`

**Solution:** Install the missing system XML libraries:
- Ubuntu/Debian: `sudo apt install libxml2`
- RHEL/CentOS: `sudo dnf install libxml2`

### macOS ibm_db Code Signature / Security Warnings
On modern macOS, Gatekeeper might block `clidriver` libraries downloaded by pip with a "developer cannot be verified" warning.

**Solution:**
Grant permission in **System Settings > Privacy & Security**, or remove the quarantine attribute from the `clidriver` directory:
```bash
xattr -r -d com.apple.quarantine .venv/lib/python*/site-packages/clidriver/
```

---

*Made with IBM Bob*
