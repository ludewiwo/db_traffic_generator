# Changelog

All notable changes to the Database Performance Testing Tool will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.1.0] - 2026-12-08

### Added
- **Several connections per database type**: every entry in `databases` is a named connection with an optional
  `type` (`oracle`, `postgres`, `db2`); without `type` the name is the type, so existing configurations keep working.
  The GUI has **Add Connection** and **Delete Connection**. Logs, metrics (new `connection` column in the CSV and JSON),
  the tracking of created test objects, the cleanup, `manual_cleanup.py --connection` and
  `check_test_objects.py --connection` all work per connection
- **Parallel databases**: all enabled databases can be tested at the same time
  (`parallel_databases` setting, `--parallel-databases` / `--sequential-databases` CLI flags,
  "Run all databases in parallel" GUI checkbox)
- **Dedicated DDL/DCL worker** that runs next to the DML workers
- **`manual_cleanup.py`**: removes leftover test objects and `test_user_*` users after an aborted run
- **`check_test_objects.py`**: lists test objects that are still present in the databases
- **`run.sh`**: helper script to start the tool
- **GUI**: "Configure Parallel Users" dialog per database

### Changed
- **GUI Results tab** lists only readable reports: empty (0 operations), incomplete or damaged files are hidden
  (the status bar shows how many). Only the summary is read when a report is opened, so reports of several hundred
  MB open at once instead of being loaded completely. A report without CSV no longer raises an error
- **GUI "Manual Cleanup..." button** on the Results tab: runs `manual_cleanup.py` for one or all connections and shows the output
- **GUI buttons** are dark blue with white text (contrast 8.7:1) and have hover, pressed and disabled states
- **Result files**: report files in `results/` older than `output.retention_days` (default 10 days, GUI field "Keep results (days)") are deleted at the start of every run
- **Test user cleanup**: users generated during a run (`test_user_<HHMMSS>_<nnn>`) are now found in the
  database catalog (`pg_roles` on PostgreSQL, `all_users` on Oracle) and dropped at the end of the run.
  This also removes users whose in-run `DROP USER` failed silently. Users configured in the
  configuration file (for example `TEST_USER_1`) are never touched.
- Cleanup runs in a `finally` block, so it also runs after an exception, Ctrl+C or SIGTERM
- **Graceful stop**: the first Ctrl+C or SIGTERM stops the workers and the data seeding within moments, then the
  test objects are cleaned up and the reports are written for the work done so far. A second Ctrl+C aborts
  immediately (exit code 130) without cleanup
- **GUI "Stop Test"** now ends the test with the cleanup. While it cleans up, the button becomes **Force Stop**
  (kills the process without cleanup); **Start Test** is enabled when the process has ended
- Created test objects are tracked per connection
- Test duration is configured with `execution_time_minutes`
- Operation mix is configured with `operations` (`enabled` and `percentage` per operation)
- Python 3.10 or higher is required
- Documentation refreshed to match the current code

### Security
- Removed hardcoded credentials from `manual_cleanup.py`, `check_test_objects.py`, `test_oracle_encrypted.py`
  (they read the connection data from `config/config.json`) and from the GUI documentation examples
- `sql/setup_users/*` no longer contain a password: it is requested at run time
- Users generated during a run get a random password instead of a fixed one
- Passwords are masked in the "Failed SQL" log message
- Added `.gitignore` (`config/config.json`, `config/config_test.json`, `logs/`, `results/`, `.venv/`)

### Fixed
- `batch_size` is now used when seeding data (capped at 500 on DB2)
- `manual_cleanup.py` supports `--connection` (alias `--database`) and `--config`, and works for Oracle and DB2 as well
- `docs/code-structure.png`, `.jpg` and `.pdf` regenerated from the current diagram
- Broken links to the non-existent `QUICKSTART.md`

## [2.0.0] - 2026-05-27

### Fixed
- **PostgreSQL CREATEROLE Privilege**: Fixed permission errors for role and user management operations
  - Updated `sql/setup_users/setup_all_postgres_users.sql` to grant CREATEROLE privilege to all parallel users
  - All PostgreSQL users now have proper privileges for CREATE/DROP ROLE/USER operations
  - Eliminated 100% failure rate for role/user management operations (6% of total operations)

### Changed
- **Documentation**: Completely refreshed all documentation
  - Updated README.md with comprehensive setup instructions
  - Enhanced QUICKSTART.md with troubleshooting and advanced usage
  - Added detailed PostgreSQL privilege requirements
  - Improved error handling documentation
  - Added version history section

### Added
- **CHANGELOG.md**: Added this changelog to track version history
- **Enhanced Error Handling**: Improved error messages for permission-related issues
- **Setup Validation**: Better validation of user privileges during setup

### Improved
- **User Setup Scripts**: Enhanced all database user setup scripts with proper privilege grants
- **Test Reliability**: Improved test reliability with proper privilege configuration
- **Documentation Structure**: Reorganized documentation for better clarity

## [1.0.0] - 2026-05-21

### Added
- Initial release of Database Performance Testing Tool
- Multi-database support (Oracle, PostgreSQL, DB2)
- Comprehensive SQL operations (DML, DDL, DCL, stored procedures, functions)
- Parallel execution with multiple concurrent users
- Detailed performance metrics and reporting
- JSON, CSV, and text report generation
- Configurable operation mix and timing
- Automatic deadlock detection and retry
- No client installation required for Oracle and PostgreSQL
- Comprehensive documentation and quick start guide

### Features
- **DML Operations**: SELECT, INSERT, UPDATE, DELETE
- **Stored Procedures**: Database-specific procedure calls
- **Functions**: Database-specific function calls
- **DDL Operations**: CREATE, ALTER, DROP TABLE
- **DCL Operations**: GRANT, REVOKE privileges
- **User/Role Management**: CREATE/DROP ROLE/USER
- **Performance Metrics**: Response times, throughput, success rates
- **Parallel Testing**: Multiple concurrent users per database
- **Flexible Configuration**: JSON-based configuration system

## Version Comparison

### v2.0.0 vs v1.0.0

**Key Improvements:**
- ✅ Fixed PostgreSQL permission issues (100% → 0% failure rate for role/user ops)
- ✅ Enhanced documentation with troubleshooting guides
- ✅ Improved user setup scripts with proper privileges
- ✅ Better error handling and validation
- ✅ Comprehensive changelog tracking

**Breaking Changes:**
- None - v2.0.0 is fully backward compatible with v1.0.0

**Migration Guide:**
If upgrading from v1.0.0 to v2.0.0:
1. Recreate PostgreSQL users using updated setup script:
   ```bash
   psql -U postgres -d your_database -f sql/setup_users/setup_all_postgres_users.sql
   ```
2. Verify CREATEROLE privilege is granted:
   ```sql
   SELECT rolname, rolcreaterole FROM pg_roles 
   WHERE rolname IN ('cars', 'vendor', 'customer', 'dealer', 'reader', 'readuser');
   ```
3. No other changes required - configuration and code remain compatible

## Roadmap

### Planned for v2.2.0
- [ ] MySQL/MariaDB support
- [ ] Microsoft SQL Server support
- [ ] Enhanced metrics dashboard
- [ ] Real-time monitoring interface
- [ ] Custom operation templates
- [ ] Performance comparison reports

### Planned for v3.0.0
- [ ] Web-based UI for configuration and monitoring
- [ ] Distributed testing across multiple machines
- [ ] Advanced analytics and visualization
- [ ] Machine learning-based performance prediction
- [ ] Cloud database support (AWS RDS, Azure SQL, Google Cloud SQL)

## Support

For issues, questions, or contributions:
- Review the [README.md](README.md) for detailed documentation
- Check [INSTALL_AND_START.md](INSTALL_AND_START.md) for quick setup
- Consult the [Troubleshooting](README.md#troubleshooting) section
- Open an issue on the project repository

## License

No license file is included in this repository. Add a `LICENSE` file before distributing the project.