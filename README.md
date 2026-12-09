# Database Performance Testing Tool

A multi-database traffic generator for **Oracle**, **PostgreSQL** and **IBM DB2**. It builds a car-ordering schema, fills it with data and then runs a configurable, timed mix of DML, stored procedure/function calls, DDL, DCL and user/role management against it, using several database users in parallel. Results are written as JSON, CSV and text reports.

## Features

- **Three databases**: Oracle, PostgreSQL, DB2, each run sequentially or all at the same time
- **Parallel users**: the primary user plus up to 4 additional `parallel_users` run DML concurrently (max. 5 per database)
- **Dedicated DDL/DCL worker**: DDL, DCL and user/role operations run in one separate thread as the schema owner, which avoids deadlocks and duplicate object creation
- **Configurable operation mix**: every operation type has `enabled` and `percentage`
- **Automatic deadlock retry** with exponential backoff and jitter
- **Automatic cleanup**: all generated tables, views, indexes, roles and users are dropped at the end of every run, also after an error, Ctrl+C or the GUI "Stop Test" (see [Automatic cleanup](#automatic-cleanup))
- **Reports**: JSON, CSV and a text summary
- **Tkinter GUI** for configuration, starting/stopping tests, log viewing and result browsing
- **No client installation**: Oracle (thin mode), PostgreSQL (`psycopg2-binary`) and DB2 (native `ibm_db`, no Java/JDBC)

## Quick start

```bash
# 1. Install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure databases
cp config/config.example.json config/config.json
# Edit config/config.json with your database credentials

# 3a. Start the GUI ...
python3 gui_tkinter.py

# 3b. ... or run from the command line
python3 main.py
```

More detail: [INSTALL_AND_START.md](INSTALL_AND_START.md), [DATABASE_TOOL_SETUP.md](DATABASE_TOOL_SETUP.md), [GUI_INSTALLATION.md](GUI_INSTALLATION.md), [INSTALL_PYTHON_ENV.md](INSTALL_PYTHON_ENV.md).

## Project structure

```
db_traffic_gen_v2/
├── main.py                      # CLI entry point and orchestration
├── gui_tkinter.py               # Tkinter GUI (starts main.py as a subprocess)
├── run.sh                       # Launcher: activates .venv, runs main.py "$@"
├── manual_cleanup.py            # Manual removal of leftover test objects (--connection, --config)
├── check_test_objects.py        # Lists leftover test objects (PostgreSQL, --config)
├── test_db2_operations.py       # Stand-alone DB2 connectivity/SQL check
├── test_db2_concurrency.py      # Stand-alone DB2 multi-user check
├── test_oracle_encrypted.py     # Stand-alone Oracle thick-mode/NNE connection check
├── requirements.txt
├── config/
│   ├── config.json              # Active configuration
│   ├── config.example.json      # Template
│   └── config_test.json         # Sample test configuration
├── src/
│   ├── db_connector.py          # Connections, SQL execution, deadlock retry, script runner
│   ├── sql_generator.py         # SQL generation, object tracking and cleanup
│   ├── data_populator.py        # Seed data (Faker)
│   ├── performance_metrics.py   # Metrics collection and Timer
│   └── report_generator.py      # JSON / CSV / text reports
├── sql/
│   ├── oracle/ | postgres/ | db2/
│   │   ├── create_schema.sql
│   │   ├── create_procedures.sql
│   │   ├── create_test_roles.sql
│   │   ├── drop_schema.sql
│   │   └── drop_procedures.sql
│   └── setup_users/             # One-time user and privilege setup scripts
│       ├── setup_all_oracle_users.sql
│       ├── grant_ddl_privileges_oracle.sql
│       ├── setup_all_postgres_users.sql
│       ├── grant_createrole_postgres.sql
│       ├── setup_all_db2_os_users.sh
│       ├── setup_all_db2_permissions.sql
│       └── grant_parallel_users_access.sql
├── docs/
│   ├── code-structure.md|.mmd|.png|.pdf|.jpg   # Architecture diagram
│   └── redhat9-remote-syslog-setup.md          # Receiving remote syslog on RHEL 9
├── syslog-config-gui/           # Separate Node.js rsyslog configuration tool (own README)
├── logs/                        # performance_test_<timestamp>.log (auto-created)
└── results/                     # Reports (auto-created)
```

## Prerequisites

- **Python 3.10 or higher** (required by the current `Faker`; 3.13 is used in the project environment)
- **Tkinter** for the GUI
- Oracle 12.1+, PostgreSQL or DB2 reachable over the network
- Drivers come from `requirements.txt`: `oracledb`, `psycopg2-binary`, `ibm_db`, `Faker`, `python-dateutil`

## Database user setup

The tool needs one **primary user** (the schema owner, which creates the schema and runs the DDL/DCL worker) and optionally up to four **parallel users**. Ready-made scripts are in `sql/setup_users/`. They contain no passwords: you are asked for (or pass) one password for all created users, and you then use the same value in `config/config.json`.

| Database | Command |
|----------|---------|
| Oracle | `sqlplus / as sysdba @sql/setup_users/setup_all_oracle_users.sql` (prompts for the password; plus `grant_ddl_privileges_oracle.sql` if needed) |
| PostgreSQL | `psql -U postgres -d <db> -v user_password='<password>' -f sql/setup_users/setup_all_postgres_users.sql` |
| DB2 | `sudo bash sql/setup_users/setup_all_db2_os_users.sh` (prompts for the password, or set `USER_PASSWORD`), then `db2 -tvf sql/setup_users/setup_all_db2_permissions.sql` |

Privileges required by the primary user:

- **Oracle**: `CREATE SESSION/TABLE/VIEW/PROCEDURE/SEQUENCE/TRIGGER`, `CREATE ROLE`, `DROP ANY ROLE`, `CREATE USER`, `DROP USER`, plus unlimited quota. See `setup_all_oracle_users.sql`.
- **PostgreSQL**: `CREATEROLE` (needed for `CREATE/DROP ROLE` and `CREATE/DROP USER`), `CONNECT` and `CREATE` on the schema. Without `CREATEROLE` these operations fail but the test continues.
- **DB2**: users are operating-system users, so the OS users must exist first (`setup_all_db2_os_users.sh`). The database grants (`CONNECT`, `CREATETAB`, `DBADM`, ...) are in `setup_all_db2_permissions.sql`.

During a run the tool grants the parallel users access to the schema owner's tables and routines (`grant_oracle_privileges()` and `grant_db2_privileges()` in `main.py`).

## Configuration

```bash
cp config/config.example.json config/config.json
```

```json
{
  "databases": {
    "postgres": {
      "enabled": true,
      "host": "localhost",
      "port": 5432,
      "database": "testdb",
      "username": "cars",
      "password": "your_password_here",
      "schema_owner": "public",
      "parallel_users": [
        { "username": "vendor", "password": "your_password_here", "user_label": "postgres-vendor" }
      ]
    },
    "oracle": {
      "enabled": false,
      "host": "localhost",
      "port": 1521,
      "service_name": "ORCL",
      "username": "cars",
      "password": "your_password_here",
      "schema_owner": "cars",
      "parallel_users": []
    },
    "db2": {
      "enabled": false,
      "host": "localhost",
      "port": 50000,
      "database": "testdb",
      "username": "cars",
      "password": "your_password_here",
      "schema_owner": "cars",
      "parallel_users": []
    }
  },
  "test_parameters": {
    "execution_time_minutes": 10,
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
    "timestamp_format": "%Y%m%d_%H%M%S",
    "retention_days": 10,
    "console_output": true
  }
}
```

(`operations` is shortened here; see `config/config.example.json` for the complete list.)

### Database connections

Every entry in `databases` is a **connection**. Its key is the connection name. By default the name is also the
database type (`oracle`, `postgres`, `db2`). To use several connections, also of the same type, give each one its own
name and set `type`:

```json
"databases": {
  "pg_prod":  { "type": "postgres", "enabled": true, "host": "pg1.example.com", "port": 5432, "database": "cars", "username": "cars", "password": "..." },
  "pg_test":  { "type": "postgres", "enabled": true, "host": "pg2.example.com", "port": 5432, "database": "cars", "username": "cars", "password": "..." },
  "oracle":   { "enabled": true, "host": "ora.example.com", "port": 1521, "service_name": "ORCL", "username": "cars", "password": "..." }
}
```

- The name is used in logs, reports (`connection` column in the CSV, "RESULTS BY DATABASE" in the summary) and for
  the tracking and cleanup of test objects. Names should use letters, digits, `_`, `-` and `.`.
- `type` is `oracle`, `postgres` or `db2`. It is optional when the name is the type.
- Each connection runs the schema script, which drops and recreates the tables. **Two connections must therefore not
  use the same database and schema**, or they would delete each other's data.

You can add and delete connections in the GUI (**Add Connection** / **Delete Connection** on the Configuration tab).

| Key | Meaning |
|-----|---------|
| `type` | `oracle`, `postgres` or `db2`. Optional when the connection name is the type |
| `enabled` | Include this connection in the run |
| `host`, `port` | Server address |
| `database` / `service_name` | Database name (PostgreSQL, DB2) or service name (Oracle) |
| `username`, `password` | Primary user (schema owner) |
| `schema_owner` | Schema that owns the objects. Object names in generated SQL are qualified with it |
| `parallel_users` | Optional list of extra users. Each entry takes `username`, `password` and optional `user_label` and `schema_owner`. Only the first 4 entries are used |

Passwords are stored in plain text in `config/config.json`. Keep that file out of version control and restrict its permissions.

### Test parameters

| Key | Default | Meaning |
|-----|---------|---------|
| `execution_time_minutes` | 5 | Duration of the timed workload per database |
| `run_databases_in_parallel` | `false` | Test all enabled databases at the same time |
| `dataset_size` | | Number of `car_orders` rows to have before the test starts. Existing rows are counted and only the missing ones are added. Customers are seeded at twice this number |
| `operations` | | Per operation: `enabled` and `percentage`. The percentages are used as weights, so they do not have to add up to 100 |
| `commit_frequency` | 100 | Commit every N iterations in a DML worker |
| `batch_size` | `1000` | Rows per batch when seeding data (capped at 500 on DB2 to avoid transaction log full errors) |

### Output settings

| Key | Default | Meaning |
|-----|---------|---------|
| `results_dir` | `results` | Report directory |
| `format` | `["json"]` | Any of `json`, `csv`. The text summary is always written |
| `timestamp_format` | `%Y%m%d_%H%M%S` | Timestamp used in report file names |
| `retention_days` | `10` | At the start of every run, report files in `results_dir` (`performance_test_*.json`, `performance_test_*.csv`, `performance_summary_*.txt`) older than this many days are deleted. `0` disables the deletion. Other files are never touched |
| `console_output` | `true` | Log to the console and print the summary at the end. The log file is always written |

## Usage

```bash
python3 main.py                              # config/config.json
python3 main.py --config path/to/config.json
python3 main.py --duration 600               # seconds, overrides execution_time_minutes
python3 main.py --parallel-databases         # all enabled databases at the same time
python3 main.py --sequential-databases       # one database after another
./run.sh --duration 300                      # same, after activating .venv
```

`--parallel-databases` and `--sequential-databases` override `run_databases_in_parallel`. In parallel mode the total runtime is that of the slowest database, and the concurrent connections of all databases add up. The GUI has a matching "Run all databases in parallel" checkbox.

### What a run does

1. Load the configuration, start logging to `logs/performance_test_<timestamp>.log`.
2. For each enabled database (sequentially or in parallel):
   1. Connect as the primary user and run `sql/<db>/create_schema.sql`. This **drops and recreates** the schema tables.
   2. Grant the parallel users access (Oracle, DB2), create the procedures/functions (`create_procedures.sql`) and the fixed test roles (`create_test_roles.sql`).
   3. Populate the dataset with `DataPopulator`.
   4. Start the DDL/DCL worker (schema owner, one thread) and one DML worker per configured user. All run until `execution_time_minutes` has elapsed.
3. Always, even after an error, Ctrl+C or SIGTERM: end the metrics and run the [cleanup](#automatic-cleanup).
4. Print the summary and write the reports.

### Results

```
results/
├── performance_test_<timestamp>.json      # Summary plus every operation
├── performance_test_<timestamp>.csv       # One row per operation
└── performance_summary_<timestamp>.txt    # Totals per database and operation
```

The CSV/JSON operation records contain timestamp, database, operation, `duration_ms`, success, error message, worker id and worker label.

## Test schema

The car-ordering schema is created per database by `sql/<db>/create_schema.sql`:

`customers`, `vendors`, `car_models`, `car_colors`, `car_orders` (foreign keys to the four tables above) and `order_timeline` (child of `car_orders`), with sequences, indexes and triggers that maintain `updated_at` and the delivery/payment dates. The DB2 schema additionally contains `performance_test_data`.

## Operations

`operations` keys and what they do:

| Key | Behaviour |
|-----|-----------|
| `select` | Random choice of: order by id (joined), orders by customer, by status, by color, recent timeline events, per-vendor aggregate |
| `insert` | One `car_orders` row. Customer ids are partitioned per worker to reduce deadlocks |
| `update` | Updates status, color, quantity or customer note of an order |
| `delete` | Deletes an order |
| `procedure` | Calls `update_order_status` or `update_car_price_batch` |
| `function` | Calls `calculate_order_discount`, `get_vendor_order_count`, `get_avg_price_by_status` or `is_order_overdue` |
| `ddl_create` | Creates a `test_table_*`, `test_idx_*` or `test_view_*` object |
| `ddl_drop` | Drops the oldest tracked test object |
| `ddl_alter` | Alters `car_orders` (add/modify/drop column; DB2: modify `customer_note` only) |
| `dcl_grant`, `dcl_revoke` | `GRANT`/`REVOKE SELECT, INSERT, UPDATE, DELETE` on `performance_test_data` to a configured parallel user |
| `create_role`, `drop_role` | Creates a `test_role_<HHMMSS>_<nnn>`, drops the oldest tracked one |
| `create_user`, `drop_user` | Creates a `test_user_<HHMMSS>_<nnn>`, drops the oldest tracked one |

The `create_procedures.sql` scripts define further routines (for example `get_customer_stats`, `get_order_price_percentile`, `archive_old_orders`) that the workload does not currently call.

DDL, DCL, role and user operations are executed only by the dedicated DDL/DCL worker. The DML workers skip them.

### Database-specific behaviour

- **PostgreSQL**: `ddl_create`, `ddl_drop` and `ddl_alter` are replaced by a harmless `SELECT`, because their `ACCESS EXCLUSIVE` locks caused deadlocks.
- **DB2**: `create_user` and `drop_user` are replaced by a harmless `SELECT`, because DB2 has no SQL `CREATE USER` (users are OS users). `ddl_alter` only modifies `customer_note`.
- **Oracle**: drops of tracked tables, views, indexes, roles and users inside the run are wrapped in `BEGIN ... EXCEPTION WHEN OTHERS THEN NULL; END;`, so a failed drop is not reported as an error.

## Automatic cleanup

Test objects are created with these name patterns and are tracked in memory per run:

| Object | Pattern |
|--------|---------|
| Table | `test_table_<date>_<time>_<n>` |
| Index | `test_idx_<date>_<time>_<n>` |
| View | `test_view_<date>_<time>_<n>` |
| Role | `test_role_<HHMMSS>_<nnn>` |
| User | `test_user_<HHMMSS>_<nnn>` |

`cleanup_test_objects()` in `main.py` runs in a `finally` block after the workload, so it also runs after an exception, Ctrl+C or SIGTERM (the GUI's "Stop Test").

**Stopping a run:** the first Ctrl+C or SIGTERM sets a stop flag (`STOP_EVENT` in `main.py`). The DML and DDL/DCL workers and the data seeding check it, so they end within moments instead of at the end of `execution_time_minutes`; then the cleanup runs and the reports are written for the operations done so far. The log ends with "PERFORMANCE TEST STOPPED BY USER". A **second Ctrl+C** aborts the process immediately (exit code 130) without cleanup and reports, for example when a database call hangs. For each enabled connection the cleanup connects as the primary user and calls `SQLGenerator.cleanup_all_test_objects()`, which drops views, indexes, tables, roles and users, and logs a summary with the number of dropped objects and errors.

For users, the database catalog is the source of truth. Cleanup looks up every user matching `test_user_<6 digits>_<3 digits>` (`pg_roles` on PostgreSQL, `all_users` on Oracle) and drops it. That also removes users whose in-run `DROP` failed silently and users left by an earlier aborted run. If the catalog query fails, the tracked list is used instead. Configured users such as `TEST_USER_1` do not match the pattern and are never dropped. The tracked objects are kept per connection, so cleaning up one connection does not affect another when running in parallel.

If the process is killed (`SIGKILL`), interrupted twice with Ctrl+C, stopped with "Force Stop" in the GUI, or the database connection is lost, the cleanup cannot run. The next run's cleanup removes the leftover users, or use `manual_cleanup.py`.

To remove leftovers manually run `python3 manual_cleanup.py [--connection <name>] [--config <file>]` (default connection: `postgres`). It reads the connection data from `config/config.json`. `python3 check_test_objects.py [--connection <name>]` lists what exists on a PostgreSQL connection.

Generated users get a random throw-away password, and passwords are masked in the log when a statement fails.

Cleanup requires the primary user to be allowed to drop users (`DROP USER` on Oracle, `CREATEROLE` on PostgreSQL).

## Troubleshooting

**Connection**
- Oracle: check the listener (`lsnrctl status`) and that `service_name` matches. For `ORA-12547` see [ORACLE_ORA-12547_TROUBLESHOOTING.md](ORACLE_ORA-12547_TROUBLESHOOTING.md).
- PostgreSQL: check `pg_hba.conf` and that the user may connect to the database.
- DB2: check the instance (`db2 list active databases`) and that the OS user exists. For loader errors see [INSTALL_PYTHON_ENV.md](INSTALL_PYTHON_ENV.md).

**Permission errors for roles/users**: grant `CREATEROLE` on PostgreSQL (`sql/setup_users/grant_createrole_postgres.sql`) or `CREATE USER`/`DROP USER`/`CREATE ROLE` on Oracle (`grant_ddl_privileges_oracle.sql`).

**Many failed operations**: read `logs/performance_test_<timestamp>.log`. The failing SQL and error are logged.

**Slow start**: reduce `dataset_size`. Population dominates the setup time.

## Limitations

- `create_schema.sql` drops and recreates the schema tables at every start. Do not point the tool at a database with data you want to keep.
- `dcl_grant` and `dcl_revoke` target `performance_test_data`, which only the DB2 schema script creates. On Oracle and PostgreSQL these operations fail unless you create that table.
- If no `parallel_users` are configured, `dcl_grant` and `dcl_revoke` run a harmless `SELECT` instead.
- Passwords in generated test users (`CREATE USER`) are fixed example values and the users exist only for the duration of the run.
- Maximum 5 DML workers per database, plus one DDL/DCL worker.

## Further documentation

- [CHANGELOG.md](CHANGELOG.md)
- [docs/code-structure.md](docs/code-structure.md): architecture diagram
- [docs/redhat9-remote-syslog-setup.md](docs/redhat9-remote-syslog-setup.md) and [syslog-config-gui/](syslog-config-gui/README.md): optional syslog tooling, independent of the traffic generator

Made with IBM Bob
