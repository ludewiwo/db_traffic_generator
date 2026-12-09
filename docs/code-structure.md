# Code structure

```mermaid
flowchart TD
    GUI["gui_tkinter.py: DatabaseTestGUI"] -->|"saves"| CFG["config/config.json"]
    GUI -->|"Start Test: runs main.py as subprocess"| A["main.py"]
    GUI -->|"Stop Test: SIGTERM"| SIG
    GUI -->|"Force Stop (2nd click): kill, no cleanup"| A
    GUI --> GC["Add / Delete Connection, Configure Parallel Users"]
    GC --> CFG

    A --> B["main()"]
    B --> SIG["install_signal_handlers() / request_stop()"]
    SIG -->|"SIGTERM or 1st Ctrl+C"| SE["STOP_EVENT"]
    SIG -->|"2nd Ctrl+C: exit 130, no cleanup"| X["abort"]

    B --> C["load_config()"]
    B --> D["setup_logging()"]
    B --> RET["ReportGenerator.cleanup_old_results() (retention_days)"]
    B --> E["PerformanceMetrics"]
    B --> RD["run_databases()"]
    B --> CL["cleanup_test_objects()"]
    B --> L["ReportGenerator"]

    RD -->|"sequential"| RL["run_database_with_logging(connection)"]
    RD -->|"parallel: one thread per connection"| RL
    RL --> RP["run_parallel_database_test(connection)"]
    RP --> GT["get_db_type(): type or connection name"]

    RP --> F["DatabaseConnector"]
    RP --> UC["get_database_user_configs()"]
    RP --> G["create_schema()"]
    RP --> GP["grant_oracle_privileges() / grant_db2_privileges()"]
    RP --> H["create_procedures()"]
    RP --> I["create_test_roles()"]
    RP --> J["DataPopulator (checks STOP_EVENT)"]
    RP --> DW["run_ddl_dcl_worker() (1 thread)"]
    RP --> K["run_performance_test() (up to 5 DML threads)"]

    SE -.->|"checked every iteration"| DW
    SE -.->|"checked every iteration"| K
    SE -.->|"checked per chunk"| J

    DW --> M["SQLGenerator (objects tracked per connection)"]
    DW --> F
    DW --> E
    K --> M
    K --> N["Timer"]
    K --> F
    K --> E

    J --> M
    J --> F

    L --> E

    CL -->|"always, in finally: also after stop or error"| CA["SQLGenerator.cleanup_all_test_objects(connection)"]
    CA --> CU["SQLGenerator._find_generated_users()"]
    CU --> CQ["catalog query: pg_roles (PostgreSQL), all_users (Oracle)"]
    CA --> CD["drop test_user_* users, test roles, test views, indexes and tables"]
    CL --> F

    MC["manual_cleanup.py --connection NAME"] --> CA
    CHK["check_test_objects.py --connection NAME"] --> F

    subgraph Core_Modules
        F
        M
        J
        E
        L
    end

    subgraph SQL_Assets
        S1["sql/oracle/create_schema.sql"]
        S2["sql/oracle/create_procedures.sql"]
        S3["sql/oracle/create_test_roles.sql"]
        S4["sql/postgres/create_schema.sql"]
        S5["sql/postgres/create_procedures.sql"]
        S6["sql/postgres/create_test_roles.sql"]
        S7["sql/db2/create_schema.sql"]
        S8["sql/db2/create_procedures.sql"]
        S9["sql/db2/create_test_roles.sql"]
    end

    G --> S1
    G --> S4
    G --> S7

    H --> S2
    H --> S5
    H --> S8

    I --> S3
    I --> S6
    I --> S9

    subgraph Runtime_Flow
        R1["Load config, install signal handlers"] --> R2["Delete old result files"]
        R2 --> R3["Run enabled connections (parallel or sequential)"]
        R3 --> R4["Connect, create schema, procedures and roles, grant privileges"]
        R4 --> R5["Populate seed data"]
        R5 --> R6["Timed workload: 1 DDL/DCL worker + DML workers"]
        R6 --> R7["Record metrics per connection"]
        R7 --> R8["finally: end metrics and cleanup_test_objects()"]
        R8 --> R9["Generate reports (JSON, CSV, summary)"]
    end

    subgraph Operation_Generation
        O1["SQLGenerator.get_random_operation()"] --> O2["CRUD SQL"]
        O1 --> O3["Procedure / function calls"]
        O1 --> O4["DDL operations (DDL/DCL worker only)"]
        O1 --> O5["DCL / user / role operations (DDL/DCL worker only)"]
    end

    F --> Y1["Oracle driver"]
    F --> Y2["PostgreSQL driver"]
    F --> Y3["DB2 driver"]

    L --> Z1["results/"]
    D --> Z2["logs/"]
    C --> CFG
```

## Notes

- [`main.py`](../main.py) is the application entrypoint and orchestration layer: it runs the configured connections (in parallel or one after another), starts the DDL/DCL worker and the DML workers, and runs the cleanup of test objects in a `finally` block. SIGTERM and the first Ctrl+C set `STOP_EVENT`; workers and data seeding check it, so a stopped run still cleans up and writes its reports. A second Ctrl+C aborts at once.
- [`src/db_connector.py`](../src/db_connector.py) abstracts vendor-specific database access.
- [`src/sql_generator.py`](../src/sql_generator.py) centralizes generation of CRUD, procedure/function, DDL, and DCL statements. `cleanup_all_test_objects()` finds generated `test_user_*` users in the database catalog and drops them at the end of the run.
- [`src/data_populator.py`](../src/data_populator.py) seeds the test dataset before timed execution.
- [`src/performance_metrics.py`](../src/performance_metrics.py) collects timing and success/failure metrics.
- [`src/report_generator.py`](../src/report_generator.py) writes JSON, CSV, and summary outputs to [`results/`](../results/).
- [`gui_tkinter.py`](../gui_tkinter.py) edits the configuration (add/delete connections, parallel users), starts `main.py` as a subprocess and stops it: "Stop Test" sends SIGTERM (graceful, with cleanup), "Force Stop" kills it.
- [`manual_cleanup.py`](../manual_cleanup.py) runs the same cleanup by hand for one connection (`--connection`), for example after a Force Stop or `kill -9`.
- `code-structure.png`, `.jpg` and `.pdf` are renderings of `code-structure.mmd`. Regenerate them after changing the diagram, for example with `npx @mermaid-js/mermaid-cli -i code-structure.mmd -o code-structure.png`.
