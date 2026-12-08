# Code structure

```mermaid
flowchart TD
    A["main.py"] --> B["main()"]

    B --> C["`load_config()`"]
    B --> D["`setup_logging()`"]
    B --> E["`PerformanceMetrics`"]
    B --> RD["`run_databases()`"]
    B --> CL["`cleanup_test_objects()`"]
    B --> L["`ReportGenerator`"]

    RD -->|"sequential"| RL["`run_database_with_logging()`"]
    RD -->|"parallel: one thread per database"| RL
    RL --> RP["`run_parallel_database_test()`"]

    RP --> F["`DatabaseConnector`"]
    RP --> UC["`get_database_user_configs()`"]
    RP --> G["`create_schema()`"]
    RP --> GP["grant_oracle_privileges() / grant_db2_privileges()"]
    RP --> H["`create_procedures()`"]
    RP --> I["`create_test_roles()`"]
    RP --> J["`DataPopulator`"]
    RP --> DW["run_ddl_dcl_worker() (1 thread)"]
    RP --> K["run_performance_test() (up to 5 DML threads)"]

    DW --> M["`SQLGenerator`"]
    DW --> F
    DW --> E
    K --> M
    K --> N["`Timer`"]
    K --> F
    K --> E

    J --> M
    J --> F

    L --> E

    CL --> CA["`SQLGenerator.cleanup_all_test_objects()`"]
    CA --> CU["`SQLGenerator._find_generated_users()`"]
    CU --> CQ["catalog query: pg_roles (PostgreSQL), all_users (Oracle)"]
    CA --> CD["drop test_user_* users, test roles, test tables"]
    CL --> F

    subgraph Core_Modules
        F
        M
        J
        E
        L
    end

    subgraph SQL_Assets
        S1["`sql/oracle/create_schema.sql`"]
        S2["`sql/oracle/create_procedures.sql`"]
        S3["`sql/oracle/create_test_roles.sql`"]
        S4["`sql/postgres/create_schema.sql`"]
        S5["`sql/postgres/create_procedures.sql`"]
        S6["`sql/postgres/create_test_roles.sql`"]
        S7["`sql/db2/create_schema.sql`"]
        S8["`sql/db2/create_procedures.sql`"]
        S9["`sql/db2/create_test_roles.sql`"]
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
        R1["Load config"] --> R2["Setup logging"]
        R2 --> R3["Create metrics collector"]
        R3 --> R4["Run enabled databases (parallel or sequential)"]
        R4 --> R5["Connect, create schema, procedures and roles, grant privileges"]
        R5 --> R6["Populate seed data via DataPopulator"]
        R6 --> R7["Run timed workload: 1 DDL/DCL worker + DML workers"]
        R7 --> R8["Record metrics via PerformanceMetrics.record_operation()"]
        R8 --> R9["finally: end test and cleanup_test_objects()"]
        R9 --> R10["Generate reports via ReportGenerator.generate_reports()"]
    end

    subgraph Operation_Generation
        O1["SQLGenerator.get_random_operation()"] --> O2["CRUD SQL"]
        O1 --> O3["Procedure / function calls"]
        O1 --> O4["DDL operations (DDL/DCL worker only)"]
        O1 --> O5["DCL / user / role operations (DDL/DCL worker only)"]
    end

    F --> X1["Oracle driver"]
    F --> X2["PostgreSQL driver"]
    F --> X3["DB2 driver"]

    L --> Y1["`results/`"]
    D --> Y2["`logs/`"]
    C --> Y3["`config/config.json`"]
```

## Notes

- [`main.py`](../main.py) is the application entrypoint and orchestration layer: it runs the databases (in parallel or one after another), starts the DDL/DCL worker and the DML workers, and runs the cleanup of test objects in a `finally` block.
- [`src/db_connector.py`](../src/db_connector.py) abstracts vendor-specific database access.
- [`src/sql_generator.py`](../src/sql_generator.py) centralizes generation of CRUD, procedure/function, DDL, and DCL statements. `cleanup_all_test_objects()` finds generated `test_user_*` users in the database catalog and drops them at the end of the run.
- [`src/data_populator.py`](../src/data_populator.py) seeds the test dataset before timed execution.
- [`src/performance_metrics.py`](../src/performance_metrics.py) collects timing and success/failure metrics.
- [`src/report_generator.py`](../src/report_generator.py) writes JSON, CSV, and summary outputs to [`results/`](../results/).
- [`manual_cleanup.py`](../manual_cleanup.py) runs the same cleanup by hand, for example after the GUI "Stop Test" button ended a run.
- `code-structure.png`, `.jpg` and `.pdf` are renderings of `code-structure.mmd`. Regenerate them after changing the diagram, for example with `npx @mermaid-js/mermaid-cli -i code-structure.mmd -o code-structure.png`.
