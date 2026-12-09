#!/usr/bin/env python3
"""
Database Performance Testing Tool - Main Script
Orchestrates performance testing across Oracle, PostgreSQL, and DB2 databases.
"""

import argparse
import json
import logging
import sys
import os
import signal
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, Any, List, Optional

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.db_connector import DatabaseConnector
from src.sql_generator import SQLGenerator
from src.performance_metrics import PerformanceMetrics, Timer
from src.data_populator import DataPopulator
from src.report_generator import ReportGenerator


def setup_logging(console_output: bool = True):
    """
    Setup logging configuration.
    
    Args:
        console_output: Whether to output logs to console
    """
    from datetime import datetime
    
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Create logs directory
    os.makedirs('logs', exist_ok=True)
    
    # Generate timestamp for log filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_filename = f'logs/performance_test_{timestamp}.log'
    
    # Configure logging
    handlers: list = [
        logging.FileHandler(log_filename)
    ]
    
    if console_output:
        handlers.append(logging.StreamHandler(sys.stdout))
    
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=handlers,
        force=True
    )
    
    # Log the filename being used
    logging.info(f"Logging to: {log_filename}")


def load_config(config_path: str = 'config/config.json') -> Dict[str, Any]:
    """
    Load configuration from JSON file.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Dict containing configuration
    """
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        logging.info(f"Configuration loaded from {config_path}")
        return config
    except Exception as e:
        logging.error(f"Failed to load configuration: {str(e)}")
        sys.exit(1)


# Set when the user stops the test (SIGTERM from the GUI "Stop Test" button, or Ctrl+C).
# The workers and the data seeding check it, so that the run ends early but still
# cleans up the test objects and writes the reports.
STOP_EVENT = threading.Event()


def request_stop(signum=None, frame=None) -> None:
    """
    Signal handler: ask all workers to stop (graceful stop with cleanup).
    A second Ctrl+C aborts the process immediately, without cleanup and reports.
    """
    if STOP_EVENT.is_set():
        if signum == signal.SIGINT:
            logging.error("Second Ctrl+C: aborting immediately, test objects were NOT cleaned up. "
                          "Run 'python manual_cleanup.py' to remove them.")
            logging.shutdown()
            os._exit(130)
        return
    STOP_EVENT.set()
    name = signal.Signals(signum).name if signum else 'stop request'
    logging.warning(f"{name} received: stopping the test, test objects will be cleaned up "
                    "(press Ctrl+C again to abort immediately without cleanup)")


def install_signal_handlers() -> None:
    """Stop gracefully on SIGTERM and on the first SIGINT (Ctrl+C). Main thread only."""
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)


SUPPORTED_DB_TYPES = ('oracle', 'postgres', 'db2')


def get_db_type(name: str, db_config: Dict[str, Any]) -> str:
    """
    Return the database type of a configured connection.

    A connection is an entry of the "databases" section. Its key is the connection
    name; the optional "type" setting selects oracle, postgres or db2. Without
    "type" the key itself is the type (e.g. "oracle"), which keeps older
    configuration files working.
    """
    return str(db_config.get('type') or name).lower()


def grant_db2_privileges(db_config: Dict[str, Any]) -> bool:
    """
    Grant privileges to DB2 parallel users after schema creation.
    This is necessary because DROP TABLE removes all privileges.
    Also grants EXECUTE privileges on all procedures and functions.
    
    Args:
        db_config: Configuration of the database connection
        
    Returns:
        bool: True if privileges granted successfully
    """
    try:
        import ibm_db
        
        schema_owner = db_config.get('schema_owner', db_config['username']).upper()
        parallel_users = db_config.get('parallel_users', [])
        
        if not parallel_users:
            logging.warning("No parallel users configured for DB2")
            return True
        
        # Connect using ibm_db directly with autocommit
        conn_str = (
            f"DATABASE={db_config['database']};"
            f"HOSTNAME={db_config['host']};"
            f"PORT={db_config['port']};"
            f"PROTOCOL=TCPIP;"
            f"UID={db_config['username']};"
            f"PWD={db_config['password']};"
        )
        
        conn = ibm_db.connect(conn_str, "", "")
        ibm_db.autocommit(conn, ibm_db.SQL_AUTOCOMMIT_ON)
        
        tables = ['CAR_ORDERS', 'CUSTOMERS', 'VENDORS', 'CAR_MODELS', 'CAR_COLORS',
                  'ORDER_TIMELINE', 'PERFORMANCE_TEST_DATA']
        
        grant_count = 0
        
        # Grant table privileges
        for user_config in parallel_users:
            username = user_config['username'].upper()
            
            for table in tables:
                qualified_table = f"{schema_owner}.{table}"
                sql = f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE {qualified_table} TO USER {username}"
                
                try:
                    ibm_db.exec_immediate(conn, sql)
                    grant_count += 1
                except Exception as e:
                    logging.warning(f"Failed to grant {table} to {username}: {e}")
        
        # Grant EXECUTE privileges on procedures and functions
        try:
            # Get all routines in schema
            stmt = ibm_db.exec_immediate(conn, f"""
                SELECT ROUTINENAME, ROUTINETYPE
                FROM SYSCAT.ROUTINES
                WHERE ROUTINESCHEMA = '{schema_owner}'
            """)
            
            routines = []
            row = ibm_db.fetch_assoc(stmt)
            while row:
                routines.append((row['ROUTINENAME'], row['ROUTINETYPE']))
                row = ibm_db.fetch_assoc(stmt)
            
            # Grant EXECUTE to each user
            for routine_name, routine_type in routines:
                routine_type_name = "PROCEDURE" if routine_type.strip() == "P" else "FUNCTION"
                
                for user_config in parallel_users:
                    username = user_config['username'].upper()
                    sql = f"GRANT EXECUTE ON {routine_type_name} {schema_owner}.{routine_name} TO USER {username}"
                    
                    try:
                        ibm_db.exec_immediate(conn, sql)
                        grant_count += 1
                    except Exception as e:
                        error_msg = str(e)
                        if "SQL0569N" not in error_msg:  # Ignore "already granted" errors
                            logging.warning(f"Failed to grant EXECUTE on {routine_name} to {username}: {e}")
            
            logging.info(f"Granted EXECUTE on {len(routines)} routines to {len(parallel_users)} users")
            
        except Exception as e:
            logging.warning(f"Failed to grant EXECUTE privileges: {e}")
        
        ibm_db.close(conn)
        logging.info(f"Granted {grant_count} total privileges to {len(parallel_users)} DB2 parallel users")
        return True
        
    except Exception as e:
        logging.error(f"Failed to grant DB2 privileges: {e}")
        return False


def grant_oracle_privileges(db_config: Dict[str, Any]) -> bool:
    """
    Grant privileges to Oracle parallel users after schema creation.
    This is necessary so parallel users can access tables owned by the schema owner.
    Also grants EXECUTE privileges on all procedures and functions.
    
    Args:
        db_config: Configuration of the database connection
        
    Returns:
        bool: True if privileges granted successfully
    """
    try:
        import oracledb
        
        schema_owner = db_config.get('schema_owner', db_config['username']).upper()
        parallel_users = db_config.get('parallel_users', [])
        
        if not parallel_users:
            logging.warning("No parallel users configured for Oracle")
            return True
        
        # Connect as schema owner
        dsn = oracledb.makedsn(
            db_config['host'],
            db_config['port'],
            service_name=db_config['service_name']
        )
        
        conn = oracledb.connect(
            user=db_config['username'],
            password=db_config['password'],
            dsn=dsn
        )
        
        cursor = conn.cursor()
        
        tables = ['CAR_ORDERS', 'CUSTOMERS', 'VENDORS', 'CAR_MODELS', 'CAR_COLORS',
                  'ORDER_TIMELINE']
        
        grant_count = 0
        
        # Grant table privileges (DML + DDL)
        for user_config in parallel_users:
            username = user_config['username'].upper()
            
            # Note: System privileges (CREATE TABLE, CREATE VIEW, CREATE SEQUENCE)
            # are granted by DBA during user setup - no need to grant here
            
            for table in tables:
                # Grant DML privileges
                sql = f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO {username}"
                
                try:
                    cursor.execute(sql)
                    grant_count += 1
                except Exception as e:
                    error_str = str(e)
                    if "ORA-01749" not in error_str:
                        logging.warning(f"Failed to grant DML on {table} to {username}: {e}")
                
                # Grant DDL privileges (INDEX, ALTER, REFERENCES)
                ddl_sql = f"GRANT INDEX, ALTER, REFERENCES ON {table} TO {username}"
                
                try:
                    cursor.execute(ddl_sql)
                    grant_count += 1
                except Exception as e:
                    error_str = str(e)
                    if "ORA-01749" not in error_str:
                        logging.warning(f"Failed to grant DDL on {table} to {username}: {e}")
        
        # Grant EXECUTE privileges on procedures and functions
        try:
            # Get all procedures and functions
            cursor.execute("""
                SELECT object_name, object_type
                FROM user_objects
                WHERE object_type IN ('PROCEDURE', 'FUNCTION')
            """)
            
            routines = cursor.fetchall()
            
            # Grant EXECUTE to each user
            for routine_name, routine_type in routines:
                for user_config in parallel_users:
                    username = user_config['username'].upper()
                    sql = f"GRANT EXECUTE ON {routine_name} TO {username}"
                    
                    try:
                        cursor.execute(sql)
                        grant_count += 1
                    except Exception as e:
                        error_str = str(e)
                        if "ORA-01749" not in error_str:
                            logging.warning(f"Failed to grant EXECUTE on {routine_name} to {username}: {e}")
            
            logging.info(f"Granted EXECUTE on {len(routines)} routines to {len(parallel_users)} Oracle users")
            
        except Exception as e:
            logging.warning(f"Failed to grant EXECUTE privileges: {e}")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logging.info(f"Granted {grant_count} total privileges to {len(parallel_users)} Oracle parallel users")
        return True
        
    except Exception as e:
        logging.error(f"Failed to grant Oracle privileges: {e}")
        return False


def create_schema(db_connector: DatabaseConnector, db_type: str) -> bool:
    """
    Create database schema.
    
    Args:
        db_connector: Database connector instance
        db_type: Database type
        
    Returns:
        bool: True if successful
    """
    script_path = f"sql/{db_type}/create_schema.sql"
    
    if not os.path.exists(script_path):
        logging.error(f"Schema script not found: {script_path}")
        return False
    
    logging.info(f"Creating schema for {db_type}...")
    success = db_connector.execute_script(script_path)
    
    if success:
        logging.info(f"Schema created successfully for {db_type}")
    else:
        logging.error(f"Failed to create schema for {db_type}")
    
    return success


def create_procedures(db_connector: DatabaseConnector, db_type: str) -> bool:
    """
    Create stored procedures and functions.
    
    Args:
        db_connector: Database connector instance
        db_type: Database type
        
    Returns:
        bool: True if successful
    """
    script_path = f"sql/{db_type}/create_procedures.sql"
    
    if not os.path.exists(script_path):
        logging.warning(f"Procedures script not found: {script_path}. Skipping procedure creation.")
        return True  # Not an error if procedures don't exist
    
    logging.info(f"Creating stored procedures and functions for {db_type}...")
    success = db_connector.execute_script(script_path)
    
    if success:
        logging.info(f"Stored procedures and functions created successfully for {db_type}")
    else:
        logging.warning(f"Failed to create some procedures/functions for {db_type}. Continuing anyway...")
        # Don't fail the entire test if procedures fail
        return True
    
    return success


def create_test_roles(db_connector: DatabaseConnector, db_type: str) -> bool:
    """
    Create test roles for GRANT/REVOKE operations.
    
    Args:
        db_connector: Database connector instance
        db_type: Database type
        
    Returns:
        bool: True if successful
    """
    script_path = f"sql/{db_type}/create_test_roles.sql"
    
    if not os.path.exists(script_path):
        logging.warning(f"Test roles script not found: {script_path}. Skipping role creation.")
        return True  # Not an error if script doesn't exist
    
    logging.info(f"Creating test roles for {db_type}...")
    success = db_connector.execute_script(script_path)
    
    if success:
        logging.info(f"Test roles created successfully for {db_type}")
    else:
        logging.warning(f"Failed to create some test roles for {db_type}. Continuing anyway...")
        # Don't fail the entire test if roles fail
        return True
    
    return success


def run_performance_test(db_connector: DatabaseConnector, db_type: str,
                        config: Dict[str, Any], metrics: PerformanceMetrics,
                        worker_id: int = 1, worker_label: Optional[str] = None,
                        worker_config: Optional[Dict[str, Any]] = None,
                        exclude_ddl_dcl: bool = False,
                        connection: Optional[str] = None) -> bool:
    """
    Run performance test for a single database.
    
    Args:
        db_connector: Database connector instance
        db_type: Database type
        config: Test configuration
        metrics: Performance metrics collector
        worker_id: Worker ID for this thread
        worker_label: Label for logging
        worker_config: Worker-specific configuration
        exclude_ddl_dcl: If True, skip DDL/DCL operations (for parallel workers)
        connection: Name of the configured connection (defaults to the database type)
        
    Returns:
        bool: True if successful
    """
    try:
        test_params = dict(config['test_parameters'])
        if worker_config:
            for key in ('schema_owner', 'username', 'user_label', 'worker_id', 'total_workers'):
                if key in worker_config:
                    test_params[key] = worker_config[key]
        execution_time_minutes = test_params.get('execution_time_minutes', 5)
        commit_frequency = test_params.get('commit_frequency', 100)
        
        # Convert minutes to seconds
        execution_time_seconds = execution_time_minutes * 60
        
        # Initialize SQL generator
        sql_generator = SQLGenerator(db_type, test_params, connection)
        
        # Get data populator to find max ID and customer count
        data_populator = DataPopulator(db_connector, test_params)
        max_id = data_populator.get_max_id()
        customer_count = data_populator.get_customer_count()
        
        if max_id == 0:
            logging.warning(f"No data found in {connection or db_type} database. Skipping performance test.")
            return False
        
        effective_worker_label = worker_label or f"{connection or db_type}-worker-{worker_id}"
        logging.info(
            f"Starting performance test for {connection or db_type} [{effective_worker_label}]: "
            f"{execution_time_minutes} minutes ({execution_time_seconds} seconds)"
        )
        
        # Track start time and iteration count
        start_time = time.time()
        iteration_count = 0
        last_log_time = start_time
        
        # Run operations until time limit is reached
        while (time.time() - start_time) < execution_time_seconds and not STOP_EVENT.is_set():
            iteration_count += 1
            # Select random operation
            operation = sql_generator.get_random_operation()
            
            # Skip DDL/DCL operations if this is a parallel worker (not the DDL/DCL worker)
            if exclude_ddl_dcl and operation in ['ddl_create', 'ddl_drop', 'ddl_alter',
                                                   'dcl_grant', 'dcl_revoke',
                                                   'create_role', 'drop_role',
                                                   'create_user', 'drop_user']:
                # Skip this iteration and select a different operation
                continue
            
            # Execute operation based on type
            if operation == 'procedure':
                # Execute stored procedure
                proc_name, params = sql_generator.generate_procedure_call(max_id)
                with Timer() as timer:
                    success, result = db_connector.call_procedure(proc_name, params)
                
            elif operation == 'function':
                # Execute function
                func_name, params = sql_generator.generate_function_call(max_id)
                with Timer() as timer:
                    success, result = db_connector.call_function(func_name, params)
                
            elif operation == 'ddl_create':
                # Execute DDL CREATE (with auto-commit for DDL)
                sql, params = sql_generator.generate_ddl_create()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'ddl_drop':
                # Execute DDL DROP (with auto-commit for DDL)
                sql, params = sql_generator.generate_ddl_drop()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'ddl_alter':
                # Execute DDL ALTER (with auto-commit for DDL)
                sql, params = sql_generator.generate_ddl_alter(max_id)
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'dcl_grant':
                # Execute DCL GRANT (with auto-commit for DDL/DCL)
                sql, params = sql_generator.generate_dcl_grant()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'dcl_revoke':
                # Execute DCL REVOKE (with auto-commit for DDL/DCL)
                sql, params = sql_generator.generate_dcl_revoke()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'create_role':
                # Execute CREATE ROLE (with auto-commit for DDL/DCL)
                sql, params = sql_generator.generate_create_role()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'drop_role':
                # Execute DROP ROLE (with auto-commit for DDL/DCL)
                sql, params = sql_generator.generate_drop_role()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'create_user':
                # Execute CREATE USER (with auto-commit for DDL/DCL)
                sql, params = sql_generator.generate_create_user()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'drop_user':
                # Execute DROP USER (with auto-commit for DDL/DCL)
                sql, params = sql_generator.generate_drop_user()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            else:
                # Generate SQL based on operation type
                if operation == 'select':
                    sql, params = sql_generator.generate_select(max_id)
                elif operation == 'insert':
                    import random
                    from datetime import datetime

                    # Use actual customer count to avoid FK violations
                    # Also partition ID ranges by worker to reduce deadlocks
                    total_workers = test_params.get('total_workers', 1)
                    if customer_count > 0 and total_workers > 1:
                        # Partition customer IDs by worker
                        id_range_size = customer_count // total_workers
                        id_start = (worker_id - 1) * id_range_size + 1
                        id_end = worker_id * id_range_size if worker_id < total_workers else customer_count
                        customer_id = random.randint(id_start, max(id_end, id_start))
                    else:
                        # Fallback to simple range
                        customer_id = random.randint(1, max(customer_count, 1))
                    
                    vendor_id = random.randint(1, len(sql_generator.VENDORS))
                    car_model_id = random.randint(1, len(sql_generator.MODELS))
                    color_id = random.randint(1, len(sql_generator.CAR_COLORS))
                    order_date = datetime.now()
                    status = random.choice(sql_generator.ORDER_STATUSES)
                    quantity = random.randint(1, 3)
                    total_price = round(random.uniform(18000, 95000) * quantity, 2)
                    customer_note = f"Traffic generated order {iteration_count}"

                    sql, params = sql_generator.generate_insert(
                        customer_id,
                        vendor_id,
                        car_model_id,
                        color_id,
                        order_date,
                        status,
                        total_price,
                        quantity,
                        customer_note
                    )
                elif operation == 'update':
                    sql, params = sql_generator.generate_update(max_id)
                else:  # delete
                    sql, params = sql_generator.generate_delete(max_id)
                
                # Execute SQL and measure time
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params)
            
            # Record metrics
            error_msg = None if success else str(result)
            metrics.record_operation(
                db_type=db_type,
                connection=connection or db_type,
                operation=operation,
                duration=timer.get_duration(),
                success=success,
                error_message=error_msg,
                worker_id=worker_id,
                worker_label=effective_worker_label
            )
            
            # Commit periodically
            if iteration_count % commit_frequency == 0:
                db_connector.commit()
                elapsed_time = time.time() - start_time
                remaining_time = execution_time_seconds - elapsed_time
                logging.info(
                    f"{connection or db_type} [{effective_worker_label}]: Completed {iteration_count} "
                    f"iterations in {elapsed_time:.1f}s (remaining: {remaining_time:.1f}s)"
                )
            
            # Log progress every 30 seconds
            current_time = time.time()
            if current_time - last_log_time >= 30:
                elapsed_time = current_time - start_time
                remaining_time = execution_time_seconds - elapsed_time
                logging.info(
                    f"{connection or db_type} [{effective_worker_label}]: Progress - {iteration_count} "
                    f"iterations in {elapsed_time:.1f}s (remaining: {remaining_time:.1f}s)"
                )
                last_log_time = current_time
        
        # Final commit
        db_connector.commit()
        total_time = time.time() - start_time
        if STOP_EVENT.is_set():
            logging.warning(f"Test for {connection or db_type} [{effective_worker_label}] stopped early")
        logging.info(
            f"Performance test completed for {connection or db_type} [{effective_worker_label}]: "
            f"{iteration_count} iterations in {total_time:.1f}s"
        )
        return True
        
    except Exception as e:
        effective_worker_label = worker_label or f"{connection or db_type}-worker-{worker_id}"
        logging.error(f"Performance test failed for {connection or db_type} [{effective_worker_label}]: {str(e)}")
        return False


def run_ddl_dcl_worker(db_connector: DatabaseConnector, db_type: str,
                       config: Dict[str, Any], metrics: PerformanceMetrics,
                       worker_label: str = "ddl-dcl-worker",
                       connection: Optional[str] = None) -> bool:
    """
    Run DDL/DCL operations in a single thread using the schema owner (cars user).
    This prevents deadlocks and duplicate object creation issues.
    
    Args:
        db_connector: Database connector instance (must be schema owner)
        db_type: Database type
        config: Test configuration
        metrics: Performance metrics collector
        worker_label: Label for logging
        connection: Name of the configured connection (defaults to the database type)
        
    Returns:
        bool: True if successful
    """
    try:
        test_params = config['test_parameters']
        execution_time_minutes = test_params.get('execution_time_minutes', 5)
        commit_frequency = test_params.get('commit_frequency', 100)
        
        # Convert minutes to seconds
        execution_time_seconds = execution_time_minutes * 60
        
        # Initialize SQL generator
        sql_generator = SQLGenerator(db_type, test_params, connection)
        
        # Get data populator to find max ID
        data_populator = DataPopulator(db_connector, test_params)
        max_id = data_populator.get_max_id()
        
        if max_id == 0:
            logging.warning(f"No data found in {connection or db_type} database for DDL/DCL worker. Skipping...")
            return False
        
        logging.info(
            f"Starting DDL/DCL worker for {connection or db_type} [{worker_label}]: "
            f"{execution_time_minutes} minutes ({execution_time_seconds} seconds)"
        )
        
        # Track start time and iteration count
        start_time = time.time()
        iteration_count = 0
        last_log_time = start_time
        
        # DDL/DCL operations only
        ddl_dcl_operations = ['ddl_create', 'ddl_drop', 'ddl_alter',
                              'dcl_grant', 'dcl_revoke',
                              'create_role', 'drop_role',
                              'create_user', 'drop_user']
        
        # Run operations until time limit is reached
        while (time.time() - start_time) < execution_time_seconds and not STOP_EVENT.is_set():
            iteration_count += 1
            
            # Select random DDL/DCL operation
            operation = sql_generator.get_random_operation()
            
            # Skip if not a DDL/DCL operation
            if operation not in ddl_dcl_operations:
                continue
            
            # Execute operation based on type
            if operation == 'ddl_create':
                sql, params = sql_generator.generate_ddl_create()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'ddl_drop':
                sql, params = sql_generator.generate_ddl_drop()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'ddl_alter':
                sql, params = sql_generator.generate_ddl_alter(max_id)
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'dcl_grant':
                sql, params = sql_generator.generate_dcl_grant()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'dcl_revoke':
                sql, params = sql_generator.generate_dcl_revoke()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'create_role':
                sql, params = sql_generator.generate_create_role()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'drop_role':
                sql, params = sql_generator.generate_drop_role()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'create_user':
                sql, params = sql_generator.generate_create_user()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
                    
            elif operation == 'drop_user':
                sql, params = sql_generator.generate_drop_user()
                with Timer() as timer:
                    success, result = db_connector.execute_sql(sql, params, auto_commit=True)
            else:
                continue
            
            # Record metrics
            error_msg = None if success else str(result)
            metrics.record_operation(
                db_type=db_type,
                connection=connection or db_type,
                operation=operation,
                duration=timer.get_duration(),
                success=success,
                error_message=error_msg,
                worker_id=0,  # Special ID for DDL/DCL worker
                worker_label=worker_label
            )
            
            # Log progress every 30 seconds
            current_time = time.time()
            if current_time - last_log_time >= 30:
                elapsed_time = current_time - start_time
                remaining_time = execution_time_seconds - elapsed_time
                logging.info(
                    f"{connection or db_type} [{worker_label}]: Progress - {iteration_count} "
                    f"DDL/DCL operations in {elapsed_time:.1f}s (remaining: {remaining_time:.1f}s)"
                )
                last_log_time = current_time
        
        total_time = time.time() - start_time
        logging.info(
            f"DDL/DCL worker completed for {connection or db_type} [{worker_label}]: "
            f"{iteration_count} operations in {total_time:.1f}s"
        )
        return True
        
    except Exception as e:
        logging.error(f"DDL/DCL worker failed for {connection or db_type} [{worker_label}]: {str(e)}")
        return False


def get_database_user_configs(db_type: str, db_config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Build the list of database user configurations for parallel traffic generation.

    Supports a primary configured user plus up to 4 additional users in the
    optional "parallel_users" list, for a maximum of 5 users per database.
    """
    primary_user_config = dict(db_config)
    primary_user_config.setdefault('user_label', primary_user_config.get('username', f'{db_type}_primary'))
    primary_user_config['worker_id'] = 1
    primary_user_config.setdefault('schema_owner', primary_user_config.get('username'))

    configured_parallel_users = db_config.get('parallel_users', [])
    limited_parallel_users = configured_parallel_users[:4]

    user_configs = [primary_user_config]

    for index, user_config in enumerate(limited_parallel_users, start=2):
        merged_user_config = dict(db_config)
        merged_user_config.update(user_config)
        merged_user_config['enabled'] = db_config.get('enabled', False)
        merged_user_config['worker_id'] = index
        merged_user_config.setdefault('user_label', merged_user_config.get('username', f'{db_type}_user_{index}'))
        merged_user_config.setdefault('schema_owner', db_config.get('schema_owner', db_config.get('username')))
        user_configs.append(merged_user_config)

    # Add total_workers to all configs for ID partitioning
    total_workers = len(user_configs)
    for config in user_configs:
        config['total_workers'] = total_workers

    return user_configs


def run_parallel_database_test(
    connection: str,
    db_config: Dict[str, Any],
    config: Dict[str, Any],
    metrics: PerformanceMetrics
) -> bool:
    """
    Run traffic generation for one configured connection using up to 5 users in parallel.

    Args:
        connection: Connection name (key in the "databases" section)
        db_config: Configuration of this connection
    """
    db_type = get_db_type(connection, db_config)
    user_configs = get_database_user_configs(connection, db_config)
    max_workers = min(len(user_configs), 5)

    logging.info(
        f"{connection} ({db_type}) configured for parallel traffic with {len(user_configs)} "
        f"user(s), using {max_workers} worker(s)"
    )

    base_connector = DatabaseConnector(db_type, db_config)

    if not base_connector.connect():
        logging.error(f"Failed to connect to {connection}. Skipping...")
        return False

    try:
        if not create_schema(base_connector, db_type):
            logging.error(f"Failed to create schema for {connection}. Skipping...")
            return False

        # Grant table privileges to parallel users after schema creation
        # This is necessary because DROP TABLE removes all privileges (DB2)
        # or because parallel users need access to schema owner's tables (Oracle)
        if db_type == 'db2':
            logging.info("Granting table privileges to DB2 parallel users...")
            if not grant_db2_privileges(db_config):
                logging.warning("Failed to grant DB2 table privileges, but continuing...")
        elif db_type == 'oracle':
            logging.info("Granting table privileges to Oracle parallel users...")
            if not grant_oracle_privileges(db_config):
                logging.warning("Failed to grant Oracle table privileges, but continuing...")

        if STOP_EVENT.is_set():
            logging.warning(f"Stop requested: skipping the test for {connection}")
            return False

        create_procedures(base_connector, db_type)
        create_test_roles(base_connector, db_type)
        
        # Grant EXECUTE privileges on procedures/functions after creating them
        if db_type == 'db2':
            logging.info("Granting EXECUTE privileges on procedures/functions to DB2 parallel users...")
            if not grant_db2_privileges(db_config):
                logging.warning("Failed to grant DB2 EXECUTE privileges, but continuing...")
        elif db_type == 'oracle':
            logging.info("Granting EXECUTE privileges on procedures/functions to Oracle parallel users...")
            if not grant_oracle_privileges(db_config):
                logging.warning("Failed to grant Oracle EXECUTE privileges, but continuing...")

        dataset_size = config['test_parameters']['dataset_size']
        logging.info(f"Populating {connection} with {dataset_size} records...")

        data_populator = DataPopulator(base_connector, config['test_parameters'], should_stop=STOP_EVENT.is_set)
        current_count = data_populator.get_record_count()

        if current_count >= dataset_size:
            logging.info(f"Database already contains {current_count} records. Skipping population.")
        else:
            records_to_add = dataset_size - current_count
            logging.info(f"Adding {records_to_add} records to existing {current_count} records...")
            if not data_populator.populate(records_to_add):
                if STOP_EVENT.is_set():
                    logging.warning(f"Stop requested while populating {connection}")
                else:
                    logging.error(f"Failed to populate {connection}. Skipping performance test...")
                return False
        if STOP_EVENT.is_set():
            logging.warning(f"Stop requested: skipping the test for {connection}")
            return False
    finally:
        base_connector.close()

    # Start DDL/DCL worker in a separate thread using schema owner (cars user)
    # This runs in a single thread to avoid deadlocks and duplicate object creation
    ddl_dcl_connector = DatabaseConnector(db_type, db_config)
    ddl_dcl_future = None
    worker_results = []  # Initialize worker_results list
    
    if not ddl_dcl_connector.connect():
        logging.error(f"Failed to connect DDL/DCL worker for {connection}")
    else:
        logging.info(f"Starting dedicated DDL/DCL worker for {connection} using schema owner: {db_config.get('schema_owner', db_config.get('username'))}")
        
        # Start DDL/DCL worker in executor
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix=f"{connection}_ddl_dcl") as ddl_executor:
            ddl_dcl_future = ddl_executor.submit(
                run_ddl_dcl_worker,
                ddl_dcl_connector,
                db_type,
                config,
                metrics,
                f"{connection}-ddl-dcl-worker",
                connection
            )
            
            # Now start parallel DML workers (excluding DDL/DCL operations)
            def worker(worker_config: Dict[str, Any]) -> bool:
                worker_id = worker_config['worker_id']
                worker_label = worker_config.get('user_label', worker_config.get('username', f'{connection}_worker_{worker_id}'))
                worker_connector = DatabaseConnector(db_type, worker_config)

                if not worker_connector.connect():
                    logging.error(f"Worker connection failed for {connection} [{worker_label}]")
                    return False

                try:
                    # Exclude DDL/DCL operations for parallel workers
                    return run_performance_test(
                        worker_connector,
                        db_type,
                        config,
                        metrics,
                        worker_id=worker_id,
                        worker_label=worker_label,
                        worker_config=worker_config,
                        exclude_ddl_dcl=True,  # Parallel workers skip DDL/DCL
                        connection=connection
                    )
                finally:
                    worker_connector.close()

            with ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix=f"{connection}_traffic") as executor:
                future_map = {
                    executor.submit(worker, user_config): user_config
                    for user_config in user_configs
                }

                for future in as_completed(future_map):
                    user_config = future_map[future]
                    worker_label = user_config.get('user_label', user_config.get('username', connection))

                    try:
                        worker_results.append(future.result())
                    except Exception as exc:
                        logging.error(f"Unhandled worker error for {connection} [{worker_label}]: {exc}")
                        worker_results.append(False)

            successful_workers = sum(1 for result in worker_results if result)
            logging.info(
                f"{connection} parallel DML execution finished: "
                f"{successful_workers}/{len(worker_results)} workers successful"
            )
            
            # Wait for DDL/DCL worker to complete
            try:
                ddl_dcl_result = ddl_dcl_future.result()
                logging.info(f"{connection} DDL/DCL worker finished: {'successful' if ddl_dcl_result else 'failed'}")
                worker_results.append(ddl_dcl_result)
            except Exception as exc:
                logging.error(f"Unhandled DDL/DCL worker error for {connection}: {exc}")
                worker_results.append(False)
        
        ddl_dcl_connector.close()

    return all(worker_results) if worker_results else False


def run_database_with_logging(
    connection: str,
    db_config: Dict[str, Any],
    config: Dict[str, Any],
    metrics: PerformanceMetrics
) -> bool:
    """Run the test for one connection and log a start/finish banner."""
    db_type = get_db_type(connection, db_config)
    if STOP_EVENT.is_set():
        logging.warning(f"Stop requested: connection {connection} is skipped")
        return False
    logging.info(f"\n{'='*80}")
    logging.info(f"Processing connection {connection} ({db_type.upper()})")
    logging.info(f"{'='*80}")

    try:
        success = run_parallel_database_test(connection, db_config, config, metrics)
    except Exception as exc:
        logging.error(f"Unhandled error in connection {connection}: {exc}", exc_info=True)
        success = False

    if not success:
        logging.error(f"{'='*80}")
        logging.error(f"FAILED TO COMPLETE TEST FOR CONNECTION {connection}")
        logging.error(f"{'='*80}")
    else:
        logging.info(f"{'='*80}")
        logging.info(f"COMPLETED TEST FOR CONNECTION {connection} SUCCESSFULLY")
        logging.info(f"{'='*80}")

    return success


def run_databases(
    enabled_databases: Dict[str, Dict[str, Any]],
    config: Dict[str, Any],
    metrics: PerformanceMetrics,
    parallel: bool
) -> Dict[str, bool]:
    """
    Run the test for all enabled databases, one after another or all at once.

    Args:
        enabled_databases: Enabled connection configurations by connection name
        config: Full configuration
        metrics: Shared (thread-safe) performance metrics collector
        parallel: True to run all databases at the same time

    Returns:
        Dict mapping connection name to success flag
    """
    results: Dict[str, bool] = {}

    if not parallel or len(enabled_databases) < 2:
        logging.info("Database execution mode: sequential")
        for connection, db_config in enabled_databases.items():
            results[connection] = run_database_with_logging(connection, db_config, config, metrics)
        return results

    logging.info(f"Database execution mode: parallel ({len(enabled_databases)} connections at the same time)")
    with ThreadPoolExecutor(max_workers=len(enabled_databases), thread_name_prefix="db") as executor:
        future_map = {
            executor.submit(run_database_with_logging, connection, db_config, config, metrics): connection
            for connection, db_config in enabled_databases.items()
        }
        for future in as_completed(future_map):
            results[future_map[future]] = future.result()

    return results


def parse_arguments():
    """
    Parse command-line arguments.
    
    Returns:
        Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description='Database Performance Testing Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--duration',
        type=int,
        help='Test duration in seconds (overrides config file)'
    )
    parser.add_argument(
        '--config',
        default='config/config.json',
        help='Path to configuration file (default: config/config.json)'
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        '--parallel-databases',
        dest='parallel_databases',
        action='store_true',
        default=None,
        help='Run all enabled databases at the same time '
             '(overrides test_parameters.run_databases_in_parallel)'
    )
    mode_group.add_argument(
        '--sequential-databases',
        dest='parallel_databases',
        action='store_false',
        help='Run enabled databases one after another '
             '(overrides test_parameters.run_databases_in_parallel)'
    )
    return parser.parse_args()


def cleanup_test_objects(enabled_databases: Dict[str, Dict[str, Any]]) -> None:
    """Drop all test objects (tables, views, indexes, roles, users) created during the run."""
    from src.sql_generator import SQLGenerator

    logging.info("\n" + "="*80)
    logging.info("CLEANING UP TEST OBJECTS")
    logging.info("="*80)

    for connection, db_config in enabled_databases.items():
        db_type = get_db_type(connection, db_config)
        try:
            logging.info(f"\nCleaning up test objects for {connection} ({db_type})...")

            # Create a temporary connector for cleanup using schema owner credentials
            cleanup_connector = DatabaseConnector(db_type, db_config)

            if cleanup_connector.connect():
                try:
                    cleanup_stats = SQLGenerator.cleanup_all_test_objects(
                        cleanup_connector,
                        db_type,
                        logging.getLogger(__name__),
                        connection
                    )
                finally:
                    cleanup_connector.close()

                total_dropped = (cleanup_stats['tables'] + cleanup_stats['views'] +
                                 cleanup_stats['indexes'] + cleanup_stats['roles'] +
                                 cleanup_stats['users'])

                if total_dropped > 0:
                    logging.info(f"Successfully cleaned up {total_dropped} test objects from {connection}")
                else:
                    logging.info(f"No test objects to clean up for {connection}")

                if cleanup_stats['errors'] > 0:
                    logging.warning(f"Encountered {cleanup_stats['errors']} errors during cleanup")
            else:
                logging.error(f"Failed to connect to {connection} for cleanup")

        except Exception as e:
            logging.error(f"Error during cleanup for {connection}: {str(e)}")

    logging.info("\n" + "="*80)
    logging.info("CLEANUP COMPLETED")
    logging.info("="*80)


def main():
    """Main execution function."""
    # Parse command-line arguments
    args = parse_arguments()
    
    # Load configuration
    config = load_config(args.config)
    
    # Setup logging FIRST
    console_output = config.get('output', {}).get('console_output', True)
    setup_logging(console_output)
    
    # Stop gracefully on SIGTERM (GUI "Stop Test") and Ctrl+C: clean up and write the reports
    install_signal_handlers()
    
    # Override duration if specified via command line (after logging is set up)
    if args.duration:
        config['test_parameters']['execution_time_minutes'] = args.duration / 60
        logging.info(f"Duration overridden to {args.duration} seconds ({args.duration/60:.2f} minutes)")
    
    logging.info("="*80)
    logging.info("DATABASE PERFORMANCE TESTING TOOL")
    logging.info("="*80)
    
    # Delete result files that are older than output.retention_days (default 10)
    ReportGenerator(config.get('output', {})).cleanup_old_results()
    
    # Initialize metrics collector
    metrics = PerformanceMetrics()
    metrics.start_test()
    
    # Get enabled databases
    databases = config.get('databases', {})
    enabled_databases = {name: db_config for name, db_config in databases.items()
                         if db_config.get('enabled', False)}

    for name, db_config in enabled_databases.items():
        if get_db_type(name, db_config) not in SUPPORTED_DB_TYPES:
            logging.error(
                f"Connection '{name}' has unsupported database type "
                f"'{get_db_type(name, db_config)}' (supported: {', '.join(SUPPORTED_DB_TYPES)}). "
                "Set \"type\" for this connection."
            )
            sys.exit(1)
    
    if not enabled_databases:
        logging.error("No databases enabled in configuration")
        sys.exit(1)
    
    logging.info(f"Enabled connections: {', '.join(enabled_databases.keys())}")
    
    # Decide whether the databases run one after another or all at once.
    # Command line overrides the config file; default is sequential.
    if args.parallel_databases is not None:
        parallel_databases = args.parallel_databases
    else:
        parallel_databases = bool(
            config.get('test_parameters', {}).get('run_databases_in_parallel', False)
        )

    # Process each enabled database. Cleanup of the generated test objects
    # (including test_user_* database users) must happen even if the run is
    # interrupted or fails, therefore it is done in a finally block.
    try:
        run_databases(enabled_databases, config, metrics, parallel_databases)
    finally:
        # End test and collect metrics
        metrics.end_test()
        cleanup_test_objects(enabled_databases)
    
    # Print summary to console
    if console_output:
        metrics.print_summary()
    
    # Generate reports
    logging.info("\nGenerating reports...")
    report_generator = ReportGenerator(config.get('output', {}))
    
    summary = metrics.get_summary()
    all_metrics = metrics.get_all_metrics()
    
    report_files = report_generator.generate_reports(summary, all_metrics)
    
    # Also generate text summary
    timestamp = summary.get('test_start_time', '').replace(':', '').replace('-', '').replace('T', '_').split('.')[0]
    summary_file = report_generator.generate_summary_report(summary, timestamp)
    if summary_file:
        report_files['summary'] = summary_file
    
    logging.info("\nReports generated:")
    for format_type, filepath in report_files.items():
        logging.info(f"  {format_type.upper()}: {filepath}")
    
    logging.info("\n" + "="*80)
    if STOP_EVENT.is_set():
        logging.info("PERFORMANCE TEST STOPPED BY USER (test objects cleaned up)")
    else:
        logging.info("PERFORMANCE TEST COMPLETED")
    logging.info("="*80)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logging.info("\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}", exc_info=True)
        sys.exit(1)

# Made with Bob
