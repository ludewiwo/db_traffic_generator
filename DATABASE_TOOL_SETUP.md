# Database Performance Testing Tool - Command-Line Setup Guide

Short guide to install the tool and run it from the command line against Oracle, PostgreSQL and DB2. For the GUI see [GUI_INSTALLATION.md](GUI_INSTALLATION.md), for all options and behaviour see [README.md](README.md).

---

## Quick start

```bash
cd /path/to/db_traffic_gen_v2

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp config/config.example.json config/config.json
nano config/config.json          # database credentials

python main.py
```

---

## Installation

### Python

Python **3.10 or higher** is required (the current `Faker` needs it). Check with:

```bash
python3 --version
```

### Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

| Package | Purpose | Extra software needed |
|---------|---------|-----------------------|
| `oracledb` | Oracle driver, thin mode | none |
| `psycopg2-binary` | PostgreSQL driver | none |
| `ibm_db` | DB2 driver, downloads IBM `clidriver` | none (no Java/JDBC); on some Linux systems `libxml2`, see [INSTALL_PYTHON_ENV.md](INSTALL_PYTHON_ENV.md) |
| `Faker` | Test data | none |
| `python-dateutil` | Date utilities | none |

---

## Database setup

Create the users once with the scripts in `sql/setup_users/`. They contain no passwords: one password for all created users is requested at run time (PostgreSQL: `-v user_password=...`). Use the same value in `config/config.json`.

### PostgreSQL

```bash
psql -U postgres -d your_database -v user_password='<password>' -f sql/setup_users/setup_all_postgres_users.sql
```

Creates the primary user `cars` and the parallel users, all with `CREATEROLE`. `CREATEROLE` is needed for `CREATE/DROP ROLE` and `CREATE/DROP USER`. To add it later: `sql/setup_users/grant_createrole_postgres.sql`.

### Oracle

```bash
sqlplus / as sysdba @sql/setup_users/setup_all_oracle_users.sql
```

Creates `cars` (schema owner, with `CREATE ROLE`, `DROP ANY ROLE`, `CREATE USER`, `DROP USER`) and the parallel users `vendor`, `dealer`, `customer`, `readuser`. Additional DDL privileges: `sql/setup_users/grant_ddl_privileges_oracle.sql`.

### DB2

DB2 users are operating-system users:

```bash
sudo bash sql/setup_users/setup_all_db2_os_users.sh
db2 connect to your_database
db2 -tvf sql/setup_users/setup_all_db2_permissions.sql
```

The script users must match the users in `config/config.json`. Table and routine access for the parallel users is granted by the tool itself during each run (`sql/setup_users/grant_parallel_users_access.sql` does the same manually).

---

## Configuration

Copy the template and edit it:

```bash
cp config/config.example.json config/config.json
```

Minimal PostgreSQL example:

```json
{
  "databases": {
    "postgres": {
      "enabled": true,
      "host": "localhost",
      "port": 5432,
      "database": "your_database",
      "username": "cars",
      "password": "your_password_here",
      "schema_owner": "public",
      "parallel_users": [
        { "username": "vendor", "password": "your_password_here", "user_label": "postgres-vendor" }
      ]
    },
    "oracle": { "enabled": false },
    "db2": { "enabled": false }
  },
  "test_parameters": {
    "execution_time_minutes": 5,
    "run_databases_in_parallel": false,
    "dataset_size": 10000,
    "operations": {
      "select":    { "enabled": true, "percentage": 40 },
      "insert":    { "enabled": true, "percentage": 20 },
      "update":    { "enabled": true, "percentage": 20 },
      "delete":    { "enabled": true, "percentage": 10 },
      "procedure": { "enabled": true, "percentage": 5 },
      "function":  { "enabled": true, "percentage": 5 }
    },
    "commit_frequency": 100
  },
  "output": {
    "results_dir": "results",
    "format": ["json", "csv"],
    "console_output": true
  }
}
```

Tips:

- Start with `execution_time_minutes: 5` and `dataset_size: 10000`.
- Set `enabled: false` for databases you do not want to test.
- DDL, DCL and user/role operations are off in the example config. Enable `ddl_create`, `ddl_drop`, `ddl_alter`, `dcl_grant`, `dcl_revoke`, `create_role`, `drop_role`, `create_user` and `drop_user` when you want them. The complete list of operation keys is in `config/config.example.json`.
- Percentages are weights and do not have to add up to 100.
- Every parameter is described in the [README](README.md#configuration).

---

## Running

```bash
source .venv/bin/activate

python main.py                          # config/config.json
python main.py --config other.json      # another config file
python main.py --duration 600           # seconds, overrides execution_time_minutes
python main.py --parallel-databases     # all enabled databases at the same time
python main.py --sequential-databases   # one after another
./run.sh --duration 300                 # same, activates .venv for you
```

The log is written to `logs/performance_test_<timestamp>.log`:

```bash
tail -f logs/performance_test_*.log
```

### What happens

1. The schema is **dropped and recreated** (`sql/<db>/create_schema.sql`), procedures and test roles are created, the dataset is populated up to `dataset_size`.
2. A DDL/DCL worker (schema owner) and one DML worker per configured user run until the time is up.
3. The generated test objects (`test_table_*`, `test_idx_*`, `test_view_*`, `test_role_*`, `test_user_*`) are dropped, also after an error, Ctrl+C or the GUI "Stop Test". See [Automatic cleanup](README.md#automatic-cleanup).
4. Reports are written to `results/`.

### Results

```
results/
├── performance_test_<timestamp>.json      # summary and every operation
├── performance_test_<timestamp>.csv       # one row per operation
└── performance_summary_<timestamp>.txt    # totals per database and operation
```

```bash
cat results/performance_summary_*.txt
```

---

## Troubleshooting

**`ModuleNotFoundError`**: activate the virtual environment and run `pip install -r requirements.txt`.

**Cannot connect**: check that the database is running, the credentials in `config/config.json`, and firewall/network settings. Oracle `ORA-12547`: [ORACLE_ORA-12547_TROUBLESHOOTING.md](ORACLE_ORA-12547_TROUBLESHOOTING.md).

**Permission denied to create role (PostgreSQL)**:

```bash
psql -U postgres -d your_database -f sql/setup_users/grant_createrole_postgres.sql
```

The test continues without role/user operations, but those operations are then reported as failed.

**DB2 native library errors**: `sudo apt install libxml2` (Debian/Ubuntu) or `sudo dnf install libxml2` (RHEL/Fedora). More in [INSTALL_PYTHON_ENV.md](INSTALL_PYTHON_ENV.md).

**Leftover test objects after a killed run** (`kill -9`, "Force Stop", a second Ctrl+C): the next run removes leftover `test_user_*` users automatically. You can also run `python3 manual_cleanup.py [--connection <name>]`; it reads the connection data from `config/config.json`.

---

## Run profiles

Adjust `test_parameters` as needed:

| Profile | `execution_time_minutes` | `dataset_size` |
|---------|--------------------------|----------------|
| Quick test | 5 | 10,000 |
| Production-like | 60 | 1,000,000 |
| Stress test | 120 | 5,000,000 |

---

## Further documentation

- [README.md](README.md): features, configuration reference, operations, cleanup
- [INSTALL_AND_START.md](INSTALL_AND_START.md): installation including the GUI
- [GUI_INSTALLATION.md](GUI_INSTALLATION.md): GUI guide
- [INSTALL_PYTHON_ENV.md](INSTALL_PYTHON_ENV.md): Python environment and drivers
- [docs/code-structure.md](docs/code-structure.md): architecture diagram
