# Database Performance Testing Tool - GUI Installation Guide

## Overview

This guide covers the installation and usage of the **Python Tkinter GUI** for the Database Performance Testing Tool. The GUI provides a native desktop interface for managing database configurations, running tests, monitoring progress, and viewing results.

## Prerequisites

- Python 3.10 or higher
- Tkinter (usually included with Python)
- All database testing tool dependencies installed (see main README.md)

## Verify Tkinter Installation

Tkinter comes pre-installed with most Python distributions. To verify:

```bash
python3 -c "import tkinter; print('Tkinter is installed')"
```

If you see "Tkinter is installed", you're ready to go!

### Installing Tkinter (if needed)

#### Linux Distributions

**Ubuntu/Debian/Linux Mint:**
```bash
sudo apt-get update
sudo apt-get install python3-tk
```

**Fedora/RHEL/CentOS/Rocky Linux/AlmaLinux:**
```bash
# For Fedora
sudo dnf install python3-tkinter

# For RHEL/CentOS 8+ (using dnf)
sudo dnf install python3-tkinter

# For older RHEL/CentOS 7 (using yum)
sudo yum install python3-tkinter
```

**openSUSE/SUSE Linux Enterprise:**
```bash
sudo zypper install python3-tk
```

**Arch Linux/Manjaro:**
```bash
sudo pacman -S tk
```

**Alpine Linux:**
```bash
sudo apk add python3-tkinter
```

**Gentoo:**
```bash
# Ensure USE flag 'tk' is enabled for Python
sudo emerge --ask dev-lang/python
```

**Verify Installation:**
After installing, verify that tkinter is working:
```bash
python3 -c "import tkinter; tkinter._test()"
```
This should open a small test window. If it does, tkinter is properly installed.

#### macOS

Tkinter is included with Python from python.org. If using Homebrew:
```bash
brew install python-tk
```

#### Windows

Tkinter is included with the official Python installer from python.org.

## Installation Steps

### 1. Ensure Python Environment is Set Up

If you haven't already set up the Python environment:

```bash
# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # Linux/macOS
# OR
.venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Verify Configuration File

Ensure your configuration file exists:

```bash
ls -l config/config.json
```

If it doesn't exist, copy the example:

```bash
cp config/config.example.json config/config.json
```

### 3. Make GUI Executable (Optional)

```bash
chmod +x gui_tkinter.py
```

## Starting the GUI

### Method 1: Direct Execution

```bash
python3 gui_tkinter.py
```

### Method 2: From Virtual Environment

```bash
# Activate virtual environment first
source .venv/bin/activate

# Run GUI
python gui_tkinter.py
```

### Method 3: As Executable (if made executable)

```bash
./gui_tkinter.py
```

## GUI Features

### 1. Configuration Tab

**Database Connections:**
- Every entry of the `databases` section is shown as its own frame, titled `<name> (<type>)`
- **Add Connection** asks for a connection name and a database type (Oracle, PostgreSQL, DB2). The name must be unique (not case-sensitive) and may contain letters, digits, `_`, `-` and `.`. You can add several connections of the same type
- **Delete Connection** removes the connection after a confirmation, from the window and immediately from the configuration file. Only that connection is removed from the file; other unsaved changes in the window (for example test parameters) stay unsaved until you click **Save Configuration**. Test objects in the database are not touched
- Enable/disable each connection, set host, port, database or service name and credentials
- Settings the GUI does not show are kept when you save. Connections with an unknown `type` are shown nowhere and saved unchanged
- Saving requires at least one connection and a numeric port
- Two connections must not use the same database and schema, because each run recreates the tables
- Automatically loads from `config/config.json`

**Configure Parallel Users:**
- Each connection has a **Configure Parallel Users** button
- The dialog lists additional database users that run the workload concurrently with the main user
- **Add User**, **Edit User** and **Delete User** manage the entries (username, password, user label)
- **Save & Close** stores the list in the configuration; click **Save Configuration** afterwards to write it to disk

**Test Parameters:**
- Execution time (minutes)
- Dataset size
- Batch size (rows per batch when seeding data; capped at 500 on DB2)
- Commit frequency
- **Keep results (days)**: result files in `results/` older than this many days are deleted when a test starts (default 10, `0` keeps all files); saved as `output.retention_days`
- **Run all databases in parallel**: when checked, all enabled connections are tested at the same time; otherwise they run one after another

**Actions:**
- **Save Configuration**: Saves all settings to `config/config.json`
- **File → Load Config**: Load configuration from a different file
- **File → Save Config**: Save current configuration

### 2. Test Control Tab

**Start/Stop Tests:**
- **Start Test**: Starts `main.py` (without arguments) in a subprocess; the settings come from `config/config.json`
- **Stop Test**: Sends SIGTERM to the subprocess. `main.py` then stops the workers, **cleans up the test objects** (tables, views, indexes, roles, `test_user_*` users), writes the reports and ends. The button changes to **Force Stop** and **Start Test** is enabled again when the process has ended

> **Force Stop:** while the test is cleaning up, a second click on the button (now labelled **Force Stop**) kills the
> process at once, for example when a database call hangs. In that case the cleanup does **not** run and
> `test_user_*` users, test roles and test tables stay in the database. Remove them with
> `python manual_cleanup.py --connection <name>` (see [README.md](README.md)) or with the **Manual Cleanup...** button
> on the Results tab.

**Real-time Status:**
- View test output in real-time
- See progress updates
- Monitor test execution

### 3. Monitoring Tab

**Log Viewing:**
- View the latest test log file
- **Refresh Logs**: Reload the most recent log
- Logs are stored in `logs/` directory

### 4. Results Tab

**Results Browser:**
- List all readable test results (left panel). Report files that cannot be shown are hidden, and the status bar tells you how many: reports with no operations (for example when no database could be reached), incomplete or damaged files (for example cut off when the process was killed while writing). The files stay on disk; old ones are removed by the retention setting
- Only the summary of a report is read, so even reports of several hundred MB open at once
- Click on a result to view details in tabular format
- Results are stored in `results/` directory

**Summary View:**
- Overview of test execution (start time, end time, duration, total operations)
- Tabular display of all operations by connection and type
- Columns: Connection, Operation, Total, Success, Failed, Success Rate, Avg/Min/Max Time
- Click column headers to sort
- Easy comparison of performance across operations

**Operations Detail View:**
- Detailed view of individual operations (up to 10,000 records)
- Filter by: All, Success only, or Failed only
- Adjustable limit: 100, 500, 1000, 5000, or 10,000 records
- Columns: Timestamp, Connection, Database, Operation, Duration, Success, Worker, Error
- Color-coded: Green (✓) for success, Red (✗) for failures
- Click column headers to sort

**Actions:**
- **Refresh Results**: Update the results list
- **Manual Cleanup...**: Opens a dialog to remove leftover test objects (generated `test_user_*` users, test roles and test tables), for example after **Force Stop** or a killed run. Choose one connection or **All connections** and click **Start Cleanup**; after a confirmation the dialog runs `manual_cleanup.py` for each selected connection and shows its output. The connection data is read from the saved configuration file (click **Save Configuration** first if you changed it). It is not available while a test is running, and the dialog cannot be closed while the cleanup runs
- Select any result to view its tabular data. A report without a CSV file (output format `json` only) shows its summary and an empty operations table
- Use filters to focus on specific operation types

## Usage Workflow

### Basic Test Execution

1. **Configure Databases** (Configuration Tab)
   - Enable the databases you want to test
   - Enter connection details
   - Set test parameters
   - Click "Save Configuration"

2. **Start Test** (Test Control Tab)
   - Click "Start Test"
   - Monitor real-time output
   - Wait for completion or click "Stop Test" to stop early (the test objects are cleaned up first)

3. **Monitor Progress** (Monitoring Tab)
   - Click "Refresh Logs" to view detailed logs
   - Check for errors or warnings

4. **View Results** (Results Tab)
   - Click "Refresh Results" to see new results
   - Select a result file to view details
   - Analyze performance metrics

### Example: Testing PostgreSQL Only

1. Go to **Configuration** tab
2. **Uncheck** Oracle and DB2 "Enabled" checkboxes
3. **Check** PostgreSQL "Enabled" checkbox
4. Enter PostgreSQL connection details:
   - Host: `<your-postgres-host>`
   - Port: `5432`
   - Database: `<your-database>`
   - Username: `<your-user>`
   - Password: `<your-password>`
5. Set test parameters:
   - Execution Time: `20` minutes
   - Dataset Size: `100000`
6. Click **"Save Configuration"**
7. Go to **Test Control** tab
8. Click **"Start Test"**
9. Monitor progress in real-time
10. When complete, go to **Results** tab to view results

## Troubleshooting

### GUI Won't Start

**Error: "No module named 'tkinter'"**
```bash
# Install Tkinter (see "Installing Tkinter" section above)
```

**Error: "no display name and no $DISPLAY environment variable"**

The GUI needs a graphical session and `$DISPLAY` was not set for the process. This typically happens when
the GUI is started from an IDE run configuration, a service, or an SSH session without X forwarding.
- Start it from a terminal inside your desktop session: `python3 gui_tkinter.py`
- Or set the variable to the value of `echo $DISPLAY` in a desktop terminal (usually `:0`), for example in the
  PyCharm run configuration under *Environment variables*: `DISPLAY=:0`
- Over SSH use `ssh -X <host>` (or `-Y`)
- Without a graphical session use the command line: `python main.py`

If `$DISPLAY` is not set, the GUI tries the first local X server socket in `/tmp/.X11-unix` automatically and
prints this hint when no display can be opened.

**Error: "Failed to load config"**
```bash
# Ensure config file exists
cp config/config.example.json config/config.json
```

### Test Won't Start

**Check:**
1. Configuration is saved (click "Save Configuration")
2. At least one database is enabled
3. Database credentials are correct
4. Virtual environment is activated (if using one)

### Can't See Test Output

**Solution:**
- The test runs in a subprocess
- Output appears in the "Test Status" area
- Check the **Monitoring** tab for detailed logs
- Logs are saved in `logs/` directory

### Results Not Showing

**Solution:**
1. Click "Refresh Results" button
2. Check that `results/` directory exists
3. Ensure tests have completed successfully
4. Look for `performance_test_*.json` files in `results/`

## File Locations

- **GUI Script**: `gui_tkinter.py`
- **Configuration**: `config/config.json`
- **Logs**: `logs/performance_test_YYYYMMDD_HHMMSS.log`
- **Results**: `results/performance_test_YYYYMMDD_HHMMSS.json`
- **Results Summary**: `results/performance_summary_YYYYMMDD_HHMMSS.txt`

## Advanced Features

### Loading Different Configurations

1. Go to **File → Load Config**
2. Select a different JSON configuration file
3. Configuration will be loaded into the UI
4. Modify as needed
5. Save with **File → Save Config**

### Viewing Multiple Results

1. Go to **Results** tab
2. Results are listed by timestamp (newest first)
3. Click any result to view its contents
4. Compare results from different test runs

### Monitoring Long-Running Tests

1. Start test in **Test Control** tab
2. Switch to **Monitoring** tab
3. Click "Refresh Logs" periodically
4. View detailed progress and metrics
5. Return to **Test Control** to see summary status

## Keyboard Shortcuts

- **File → Exit**: Quit the application (no keyboard accelerator is defined)
- **Tab**: Navigate between fields
- **Enter**: Activate focused button

## Tips

1. **Save Before Testing**: Always click "Save Configuration" before starting a test
2. **Monitor Logs**: Use the Monitoring tab to track detailed progress
3. **Multiple Tests**: You can run tests sequentially by starting new tests after completion
4. **Configuration Backup**: Save different configurations for different test scenarios
5. **Results Analysis**: Use the Results tab to compare performance across test runs

## Comparison with CLI

| Feature | GUI | CLI (`main.py`) |
|---------|-----|-----------------|
| Configuration | Visual forms | Edit JSON file |
| Test Control | Click buttons | Command line |
| Monitoring | Real-time display | Terminal output |
| Results | Built-in viewer | External tools |
| Ease of Use | Beginner-friendly | Advanced users |
| Automation | Manual | Scriptable |

## Next Steps

- Review the main [README.md](README.md) for database setup
- Check [INSTALL_AND_START.md](INSTALL_AND_START.md) for a quick start
- See [INSTALL_PYTHON_ENV.md](INSTALL_PYTHON_ENV.md) for environment setup

## Support

For issues or questions:
1. Check the logs in `logs/` directory
2. Review error messages in the GUI
3. Verify database connectivity
4. Ensure all dependencies are installed

---

**Note**: The GUI is a wrapper around the main testing tool (`main.py`). All test logic, database operations, and result generation remain the same as the CLI version.