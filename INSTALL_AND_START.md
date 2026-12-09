# Database Performance Testing Tool - Complete Installation & Startup Guide

## Quick Start

```bash
# 1. Install Python dependencies
python3 -m venv .venv
source .venv/bin/activate  # Linux/macOS
pip install -r requirements.txt

# 2. Configure databases
cp config/config.example.json config/config.json
# Edit config/config.json with your database credentials

# 3. Start the GUI
python3 gui_tkinter.py
```

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Starting the Application](#starting-the-application)
5. [Using the GUI](#using-the-gui)
6. [Using the CLI](#using-the-cli)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

- **Python 3.10 or higher**
- **Tkinter** (usually included with Python)
- **Database drivers** (installed via requirements.txt):
  - `oracledb` for Oracle
  - `psycopg2-binary` for PostgreSQL
  - `ibm_db` for DB2

### Database Requirements

At least one of the following databases must be available:
- Oracle Database 12.1 or higher (python-oracledb thin mode)
- PostgreSQL 10 or higher
- IBM DB2 11.5 or higher

The database users must exist before the first run. Use the scripts in `sql/setup_users/` (see [README.md](README.md#database-user-setup)).

### System Requirements

- **OS**: Linux, macOS, or Windows
- **RAM**: 2GB minimum, 4GB recommended
- **Disk**: 500MB free space for logs and results

---

## Installation

### Step 1: Clone or Download the Project

```bash
cd /path/to/your/projects
# If using git:
git clone <repository-url>
cd db_traffic_gen_v2
```

### Step 2: Create Python Virtual Environment

**Linux/macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows:**
```cmd
python -m venv .venv
.venv\Scripts\activate
```

### Step 3: Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Expected output:**
```
Successfully installed oracledb-... psycopg2-binary-... ibm_db-... Faker-... python-dateutil-...
```

### Step 4: Verify Tkinter Installation

```bash
python3 -c "import tkinter; print('Tkinter is installed')"
```

If you see an error, install Tkinter:

**Ubuntu/Debian:**
```bash
sudo apt-get install python3-tk
```

**Fedora/RHEL:**
```bash
sudo dnf install python3-tkinter
```

**macOS:**
```bash
brew install python-tk
```

---

## Configuration

### Step 1: Create Configuration File

```bash
cp config/config.example.json config/config.json
```

### Step 2: Edit Database Connections

Open `config/config.json` and configure your databases (shortened example; the template contains the complete `operations` list):

```json
{
  "databases": {
    "oracle": {
      "enabled": true,
      "host": "your-oracle-host",
      "port": 1521,
      "service_name": "your-service",
      "username": "your-username",
      "password": "your-password",
      "schema_owner": "your-username",
      "parallel_users": []
    },
    "postgres": {
      "enabled": true,
      "host": "your-postgres-host",
      "port": 5432,
      "database": "your-database",
      "username": "your-username",
      "password": "your-password",
      "schema_owner": "public",
      "parallel_users": []
    },
    "db2": {
      "enabled": false,
      "host": "your-db2-host",
      "port": 50000,
      "database": "your-database",
      "username": "your-username",
      "password": "your-password",
      "schema_owner": "your-username",
      "parallel_users": []
    }
  },
  "test_parameters": {
    "execution_time_minutes": 20,
    "run_databases_in_parallel": false,
    "dataset_size": 100000,
    "operations": {
      "select": { "enabled": true, "percentage": 25 },
      "insert": { "enabled": true, "percentage": 20 }
    },
    "batch_size": 1000,
    "commit_frequency": 100
  },
  "output": {
    "results_dir": "results",
    "format": ["json", "csv"],
    "console_output": true
  }
}
```

**Important:**
- Set `"enabled": true` only for databases you want to test
- Ensure credentials are correct
- The primary user (schema owner) must have DDL/DML privileges. To run the user/role operations it also needs `CREATE/DROP USER` and `CREATE/DROP ROLE` (Oracle) or `CREATEROLE` (PostgreSQL)
- Up to 4 `parallel_users` can be added, see [README.md](README.md#configuration)
- **The schema tables are dropped and recreated at each start.** Do not use a database with data you want to keep
- Passwords are stored in plain text; keep `config/config.json` out of version control

### Step 3: Test Database Connectivity

```bash
# Test Oracle connection
python3 -c "import oracledb; print('Oracle driver OK')"

# Test PostgreSQL connection
python3 -c "import psycopg2; print('PostgreSQL driver OK')"

# Test DB2 connection
python3 -c "import ibm_db; print('DB2 driver OK')"
```

---

## Starting the Application

### Option 1: GUI Application (Recommended)

**Start the GUI:**
```bash
python3 gui_tkinter.py
```

The GUI window will open with four tabs:
1. **Configuration** - Manage database settings
2. **Test Control** - Start/stop tests
3. **Monitoring** - View logs
4. **Results** - Browse test results

### Option 2: Command Line Interface

**Run a test from CLI:**
```bash
python3 main.py
# or, activating .venv automatically:
./run.sh
```

**View help:**
```bash
python3 main.py --help
```

---

## Using the GUI

### 1. Configure Databases

1. Open the **Configuration** tab
2. Enable/disable databases using checkboxes
3. Enter the connection details for each connection, use **"Add Connection"** / **"Delete Connection"** to manage several connections (also of the same database type), and **"Configure Parallel Users"** for extra users
4. Set test parameters (execution time, dataset size, batch size, commit frequency, "Run all databases in parallel")
5. Click **"Save Configuration"**

The GUI edits the connection data and these test parameters only. The `operations` percentages and the `output` section are edited directly in `config/config.json`.

### 2. Start a Test

1. Go to the **Test Control** tab
2. Click **"Start Test"**
3. Monitor real-time output in the status area
4. Wait for completion or click **"Stop Test"** to stop early

"Stop Test" asks `main.py` to stop: the workers end, the generated test objects are cleaned up and the reports are written. Clicking the button a second time (**"Force Stop"**) kills the process without the cleanup; run `python manual_cleanup.py` afterwards.

### 3. Monitor Progress

1. Go to the **Monitoring** tab
2. Click **"Refresh Logs"** to view the latest log file
3. Check for errors or warnings

### 4. View Results

1. Go to the **Results** tab
2. Select a result file from the list (left panel)
3. View the **Summary** tab for aggregated statistics:
   - Test overview (start/end time, duration, total operations)
   - Performance table by database and operation type
   - Success rates and timing statistics
4. View the **Operations Detail** tab for individual operations:
   - Filter by All/Success/Failed
   - Adjust record limit (100-10,000)
   - Sort by any column
   - Color-coded success (✓ green) and failures (✗ red)

---

## Using the CLI

### Basic Usage

```bash
# Run with default config
python3 main.py

# Use custom config file
python3 main.py --config path/to/config.json

# Run for 10 minutes (seconds, overrides execution_time_minutes)
python3 main.py --duration 600

# Test all enabled databases at the same time / one after another
python3 main.py --parallel-databases
python3 main.py --sequential-databases
```

At the end of every run the generated test objects (tables, views, indexes, roles and `test_user_*` users) are dropped, also after an error, Ctrl+C or "Stop Test". See [README.md](README.md#automatic-cleanup).

### View Results

Results are saved in the `results/` directory:

```bash
# View JSON results
cat results/performance_test_YYYYMMDD_HHMMSS.json

# View CSV results
cat results/performance_test_YYYYMMDD_HHMMSS.csv

# View summary
cat results/performance_summary_YYYYMMDD_HHMMSS.txt
```

### View Logs

Logs are saved in the `logs/` directory:

```bash
# View latest log
tail -f logs/performance_test_YYYYMMDD_HHMMSS.log

# Search for errors
grep ERROR logs/performance_test_*.log
```

---

## Troubleshooting

### GUI Won't Start

**Problem:** `ModuleNotFoundError: No module named 'tkinter'`

**Solution:**
```bash
# Ubuntu/Debian
sudo apt-get install python3-tk

# Fedora/RHEL
sudo dnf install python3-tkinter

# macOS
brew install python-tk
```

---

**Problem:** GUI window is blank or not responding

**Solution:**
1. Close the GUI
2. Check if Python process is running: `ps aux | grep gui_tkinter`
3. Kill any stuck processes: `pkill -f gui_tkinter`
4. Restart the GUI

---

### Database Connection Errors

**Problem:** `ORA-12541: TNS:no listener` (Oracle)

**Solution:**
1. Verify Oracle database is running
2. Check host and port in config.json
3. Test connection: `tnsping your-service-name`

---

**Problem:** `FATAL: password authentication failed` (PostgreSQL)

**Solution:**
1. Verify username and password in config.json
2. Check pg_hba.conf for authentication settings
3. Ensure user has necessary privileges

---

**Problem:** `SQL30081N: A communication error has been detected` (DB2)

**Solution:**
1. Verify DB2 instance is running
2. Check host and port in config.json
3. Test connection: `db2 connect to database_name`

---

### Test Execution Errors

**Problem:** Test starts but immediately fails

**Solution:**
1. Check logs in `logs/` directory
2. Verify database user has DDL/DML privileges
3. Ensure schema exists or user can create it
4. Check database disk space

---

**Problem:** "Permission denied" errors

**Solution:**
```bash
# Ensure directories are writable
chmod 755 logs results

# Check virtual environment activation
source .venv/bin/activate  # Linux/macOS
.venv\Scripts\activate     # Windows
```

---

### Performance Issues

**Problem:** GUI is slow or unresponsive during tests

**Solution:**
1. This is normal during heavy testing
2. Use the Monitoring tab instead of Test Control during execution
3. Consider reducing `dataset_size` in configuration
4. Close other applications to free up resources

---

**Problem:** Tests take too long

**Solution:**
1. Reduce `execution_time_minutes` in configuration
2. Reduce `dataset_size` for faster tests
3. Disable unused databases
4. Check database server performance

---

## File Locations

| Item | Location | Description |
|------|----------|-------------|
| GUI Application | `gui_tkinter.py` | Main GUI script |
| CLI Application | `main.py` | Command-line interface |
| Configuration | `config/config.json` | Database and test settings |
| Logs | `logs/performance_test_*.log` | Test execution logs |
| Results (JSON) | `results/performance_test_*.json` | Detailed test results |
| Results (CSV) | `results/performance_test_*.csv` | Raw operation data |
| Results (Summary) | `results/performance_summary_*.txt` | Human-readable summary |

---

## Next Steps

1. **First Time Users**: Start with the GUI and run a short test (5 minutes)
2. **Advanced Users**: Use CLI for automation and scripting
3. **Reference**: See [README.md](README.md) for all configuration options and operations
4. **Database Setup**: See database-specific SQL scripts in `sql/` directory

---

## Additional Documentation

- [README.md](README.md) - Project overview, configuration reference, operations, cleanup
- [DATABASE_TOOL_SETUP.md](DATABASE_TOOL_SETUP.md) - Command-line setup guide
- [GUI_INSTALLATION.md](GUI_INSTALLATION.md) - Detailed GUI documentation
- [INSTALL_PYTHON_ENV.md](INSTALL_PYTHON_ENV.md) - Python environment setup
- [CHANGELOG.md](CHANGELOG.md) - Version history

---

## Support

For issues or questions:
1. Check the logs in `logs/` directory
2. Review error messages in the GUI or terminal
3. Verify database connectivity
4. Ensure all dependencies are installed
5. Check that configuration file is valid JSON

---

**Last Updated:** 2026-12-08