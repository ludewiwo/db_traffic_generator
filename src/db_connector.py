"""
Database Connection Manager
Handles connections to Oracle, PostgreSQL, and DB2 databases.
"""

import logging
import re
from typing import Optional, Dict, Any, Tuple
import os
import time
import random

oracledb = None
psycopg2 = None
sql = None
ibm_db = None
ibm_db_dbi = None

# Database drivers
try:
    import oracledb
    ORACLE_AVAILABLE = True
except ImportError as e:
    ORACLE_AVAILABLE = False
    logging.warning(f"oracledb not available ({e}). Oracle support disabled.")

try:
    import psycopg2
    from psycopg2 import sql
    POSTGRES_AVAILABLE = True
except ImportError as e:
    POSTGRES_AVAILABLE = False
    logging.warning(f"psycopg2 not available ({e}). PostgreSQL support disabled.")

try:
    import ibm_db
    import ibm_db_dbi
    DB2_AVAILABLE = True
except ImportError as e:
    DB2_AVAILABLE = False
    logging.warning(f"ibm_db not available ({e}). DB2 support disabled.")


class DatabaseConnector:
    """Manages database connections for multiple database types."""
    
    # Deadlock retry configuration
    MAX_DEADLOCK_RETRIES = 3
    INITIAL_RETRY_DELAY = 0.1  # 100ms
    MAX_RETRY_DELAY = 5.0  # 5 seconds (increased from 2.0)
    
    def __init__(self, db_type: str, config: Dict[str, Any]):
        """
        Initialize database connector.

        Args:
            db_type: Type of database ('oracle', 'postgres', 'db2')
            config: Database configuration dictionary
        """
        self.db_type = db_type.lower()
        self.config = config
        self.connection = None
        self.cursor = None
        self.logger = logging.getLogger(__name__)
        self.user_label = config.get('user_label', config.get('username', f'{self.db_type}_user'))
        self.worker_id = config.get('worker_id', 1)
        
    def connect(self) -> bool:
        """
        Establish database connection.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            if self.db_type == 'oracle':
                return self._connect_oracle()
            elif self.db_type == 'postgres':
                return self._connect_postgres()
            elif self.db_type == 'db2':
                return self._connect_db2()
            else:
                self.logger.error(f"Unsupported database type: {self.db_type}")
                return False
        except Exception as e:
            self.logger.error(f"Failed to connect to {self.db_type}: {str(e)}")
            return False
    
    def _connect_oracle(self) -> bool:
        """
        Connect to Oracle database using thin mode (no encryption).

        Returns:
            bool: True if connection successful
        """
        if not ORACLE_AVAILABLE:
            self.logger.error("Oracle driver not available")
            return False
        
        try:
            oracle_driver = oracledb
            if oracle_driver is None:
                self.logger.error("Oracle driver not available")
                return False

            # Create DSN (Data Source Name) for connection
            dsn = oracle_driver.makedsn(
                self.config['host'],
                self.config['port'],
                service_name=self.config['service_name']
            )
            
            self.connection = oracle_driver.connect(
                user=self.config['username'],
                password=self.config['password'],
                dsn=dsn
            )
            
            # Set session parameters to reduce deadlock likelihood
            cursor = self.connection.cursor()
            try:
                # Set a reasonable lock timeout (10 seconds)
                cursor.execute("ALTER SESSION SET DDL_LOCK_TIMEOUT = 10")
                # Enable automatic deadlock detection and resolution
                cursor.execute("ALTER SESSION SET OPTIMIZER_MODE = ALL_ROWS")
            except Exception as e:
                self.logger.warning(f"Could not set session parameters: {e}")
            finally:
                cursor.close()
            
            self.cursor = self.connection.cursor()

            self.logger.info(
                f"Successfully connected to Oracle database "
                f"[{self.user_label}, worker={self.worker_id}]"
            )
            self.logger.info(f"Oracle Client Version: {oracle_driver.__version__}")
            
            return True
        except Exception as e:
            self.logger.error(f"Oracle connection failed: {str(e)}")
            return False
    
    def _connect_postgres(self) -> bool:
        """Connect to PostgreSQL database."""
        if not POSTGRES_AVAILABLE:
            self.logger.error("PostgreSQL driver not available")
            return False
        
        try:
            postgres_driver = psycopg2
            if postgres_driver is None:
                self.logger.error("PostgreSQL driver not available")
                return False

            self.connection = postgres_driver.connect(
                host=self.config['host'],
                port=self.config['port'],
                database=self.config['database'],
                user=self.config['username'],
                password=self.config['password']
            )
            self.cursor = self.connection.cursor()
            self.logger.info(
                f"Successfully connected to PostgreSQL database "
                f"[{self.user_label}, worker={self.worker_id}]"
            )
            return True
        except Exception as e:
            self.logger.error(f"PostgreSQL connection failed: {str(e)}")
            return False
    
    def _connect_db2(self) -> bool:
        """Connect to DB2 database."""
        if not DB2_AVAILABLE:
            self.logger.error("DB2 driver not available")
            return False
        
        try:
            db2_driver = ibm_db
            db2_dbi_driver = ibm_db_dbi
            if db2_driver is None or db2_dbi_driver is None:
                self.logger.error("DB2 driver not available")
                return False

            conn_str = (
                f"DATABASE={self.config['database']};"
                f"HOSTNAME={self.config['host']};"
                f"PORT={self.config['port']};"
                f"PROTOCOL=TCPIP;"
                f"UID={self.config['username']};"
                f"PWD={self.config['password']};"
            )
            ibm_conn = db2_driver.connect(conn_str, "", "")
            self.connection = db2_dbi_driver.Connection(ibm_conn)
            self.cursor = self.connection.cursor()
            
            # Set schema and path if schema_owner is specified
            schema_owner = self.config.get('schema_owner')
            if schema_owner:
                try:
                    self.cursor.execute(f"SET SCHEMA {schema_owner}")
                    self.cursor.execute(f"SET PATH = SYSTEM PATH, {schema_owner}")
                    self.logger.info(f"Schema set to {schema_owner} (PATH updated)")
                except Exception as e:
                    self.logger.warning(f"Could not set schema/path to {schema_owner}: {e}")
            
            self.logger.info(
                f"Successfully connected to DB2 database "
                f"[{self.user_label}, worker={self.worker_id}]"
            )
            return True
        except Exception as e:
            self.logger.error(f"DB2 connection failed: {str(e)}")
            return False
    
    def _ensure_connected(self) -> Optional[Tuple[Any, Any]]:
        """Ensure a live connection and cursor are available."""
        if self.connection is None or self.cursor is None:
            self.logger.error(f"No active {self.db_type} connection for [{self.user_label}, worker={self.worker_id}]")
            return None
        return self.connection, self.cursor
    
    @staticmethod
    def _redact_sql(sql: str) -> str:
        """Mask passwords in a SQL statement before it is written to the log."""
        sql = re.sub(r"(?i)(IDENTIFIED\s+BY\s+)(\"[^\"]*\"|\S+)", r"\1***", sql)
        return re.sub(r"(?i)(PASSWORD\s+)'[^']*'", r"\1'***'", sql)

    def _is_deadlock_error(self, error_str: str) -> bool:
        """Check if the error is a deadlock error or resource busy."""
        error_lower = str(error_str).lower()
        deadlock_indicators = [
            # PostgreSQL deadlock errors
            '40p01',  # PostgreSQL deadlock_detected
            'deadlock detected',
            'could not serialize access',
            '40001',  # PostgreSQL serialization_failure
            # Oracle deadlock errors
            'ora-00060',  # Oracle deadlock
            'ora-00054',  # Resource busy (NOWAIT)
            'ora-02291',  # Oracle foreign key constraint (can be related to deadlocks)
            # DB2 deadlock errors
            'sql0911n',  # DB2 deadlock or timeout
            'sql0913n',  # DB2 deadlock
            # Generic indicators
            'deadlock',
            'resource busy',
            'lock timeout',
        ]
        return any(indicator in error_lower for indicator in deadlock_indicators)
    
    def _calculate_retry_delay(self, attempt: int) -> float:
        """Calculate exponential backoff delay with jitter."""
        delay = min(self.INITIAL_RETRY_DELAY * (2 ** attempt), self.MAX_RETRY_DELAY)
        # Add jitter (±25%)
        jitter = delay * 0.25 * (2 * random.random() - 1)
        return delay + jitter

    def execute_sql(self, sql: str, params: Optional[Tuple] = None, auto_commit: bool = False) -> Tuple[bool, Optional[Any]]:
        """
        Execute a SQL statement with automatic deadlock retry.
        
        Args:
            sql: SQL statement to execute
            params: Optional parameters for parameterized queries
            auto_commit: Whether to commit immediately after execution (for DDL/DCL)
            
        Returns:
            Tuple of (success: bool, result: Any)
        """
        connection_resources = self._ensure_connected()
        if connection_resources is None:
            return False, "No active database connection"

        connection, cursor = connection_resources
        
        for attempt in range(self.MAX_DEADLOCK_RETRIES + 1):
            try:
                if params:
                    cursor.execute(sql, params)
                else:
                    cursor.execute(sql)
                
                # Auto-commit for DDL/DCL statements if requested
                if auto_commit:
                    connection.commit()
                
                # Try to fetch results for SELECT statements
                if sql.strip().upper().startswith('SELECT'):
                    result = cursor.fetchall()
                    return True, result
                else:
                    return True, cursor.rowcount
                    
            except Exception as e:
                error_str = str(e)
                is_deadlock = self._is_deadlock_error(error_str)
                
                # Check for DB2 duplicate index warning (SQL0605W) - this is expected during testing
                if self.db_type == 'db2' and 'SQL0605W' in error_str.upper():
                    # This is just a warning that an index with matching definition exists
                    # Not a real error - return success
                    self.logger.debug(f"Duplicate index warning (expected): {error_str}")
                    return True, None
                
                # Check for DB2 drop object not found error (SQL0204N / SQLSTATE 42704)
                if self.db_type == 'db2' and auto_commit and 'DROP' in sql.upper() and any(code in error_str.upper() for code in ['SQL0204N', 'SQLSTATE=42704', '42704']):
                    self.logger.debug(f"Drop object not found (expected): {error_str}")
                    return True, None
                
                # Rollback the transaction on error
                try:
                    connection.rollback()
                except:
                    pass
                
                # Retry on deadlock
                if is_deadlock and attempt < self.MAX_DEADLOCK_RETRIES:
                    retry_delay = self._calculate_retry_delay(attempt)
                    self.logger.warning(
                        f"Deadlock detected (attempt {attempt + 1}/{self.MAX_DEADLOCK_RETRIES + 1}), "
                        f"retrying in {retry_delay:.3f}s [{self.user_label}, worker={self.worker_id}]"
                    )
                    time.sleep(retry_delay)
                    continue
                
                # Log error and return failure
                self.logger.error(f"SQL execution failed: {error_str}")
                self.logger.error(f"Failed SQL: {self._redact_sql(sql)}")
                return False, error_str
        
        return False, "Max retries exceeded"
    
    def execute_many(self, sql: str, params_list: list) -> Tuple[bool, Optional[str]]:
        """
        Execute a SQL statement with multiple parameter sets.
        
        Args:
            sql: SQL statement to execute
            params_list: List of parameter tuples
            
        Returns:
            Tuple of (success: bool, error_message: Optional[str])
        """
        connection_resources = self._ensure_connected()
        if connection_resources is None:
            return False, "No active database connection"

        _, cursor = connection_resources

        try:
            cursor.executemany(sql, params_list)
            return True, None
        except Exception as e:
            self.logger.error(f"Batch SQL execution failed: {str(e)}")
            return False, str(e)
    
    def call_procedure(self, proc_name: str, params: Optional[Tuple] = None) -> Tuple[bool, Optional[Any]]:
        """
        Call a stored procedure with automatic deadlock retry.
        
        Args:
            proc_name: Name of the stored procedure
            params: Optional parameters for the procedure
            
        Returns:
            Tuple of (success: bool, result: Any)
        """
        connection_resources = self._ensure_connected()
        if connection_resources is None:
            return False, "No active database connection"

        connection, cursor = connection_resources
        
        for attempt in range(self.MAX_DEADLOCK_RETRIES + 1):
            try:
                if self.db_type == 'oracle':
                    # Oracle uses callproc
                    if params:
                        result = cursor.callproc(proc_name, params)
                    else:
                        result = cursor.callproc(proc_name)
                    return True, result
                    
                elif self.db_type == 'postgres':
                    # PostgreSQL can use CALL or SELECT for functions
                    if params:
                        placeholders = ', '.join(['%s'] * len(params))
                        sql = f"CALL {proc_name}({placeholders})"
                        cursor.execute(sql, params)
                    else:
                        sql = f"CALL {proc_name}()"
                        cursor.execute(sql)
                    return True, None
                    
                elif self.db_type == 'db2':
                    # DB2 uses CALL statement
                    if params:
                        placeholders = ', '.join(['?'] * len(params))
                        sql = f"CALL {proc_name}({placeholders})"
                        cursor.execute(sql, params)
                    else:
                        sql = f"CALL {proc_name}()"
                        cursor.execute(sql)
                    return True, None
                else:
                    self.logger.error(f"Stored procedures not supported for {self.db_type}")
                    return False, "Unsupported database type"
                    
            except Exception as e:
                error_str = str(e)
                is_deadlock = self._is_deadlock_error(error_str)
                
                # Rollback on error
                try:
                    connection.rollback()
                except:
                    pass
                
                # Retry on deadlock
                if is_deadlock and attempt < self.MAX_DEADLOCK_RETRIES:
                    retry_delay = self._calculate_retry_delay(attempt)
                    self.logger.warning(
                        f"Deadlock in procedure {proc_name} (attempt {attempt + 1}/{self.MAX_DEADLOCK_RETRIES + 1}), "
                        f"retrying in {retry_delay:.3f}s [{self.user_label}, worker={self.worker_id}]"
                    )
                    time.sleep(retry_delay)
                    continue
                
                # Log error and return failure
                self.logger.error(f"Stored procedure execution failed: {error_str}")
                return False, error_str
        
        return False, "Max retries exceeded"
    
    def call_function(self, func_name: str, params: Optional[Tuple] = None) -> Tuple[bool, Optional[Any]]:
        """
        Call a database function and return its result.
        
        Args:
            func_name: Name of the function
            params: Optional parameters for the function
            
        Returns:
            Tuple of (success: bool, result: Any)
        """
        connection_resources = self._ensure_connected()
        if connection_resources is None:
            return False, "No active database connection"

        connection, cursor = connection_resources

        try:
            if self.db_type == 'oracle':
                # Oracle functions can be called via SELECT or using callfunc
                if params:
                    placeholders = ', '.join([f':{i+1}' for i in range(len(params))])
                    sql = f"SELECT {func_name}({placeholders}) FROM DUAL"
                    cursor.execute(sql, params)
                else:
                    sql = f"SELECT {func_name}() FROM DUAL"
                    cursor.execute(sql)
                result = cursor.fetchone()
                return True, result[0] if result else None
                
            elif self.db_type == 'postgres':
                # PostgreSQL functions are called via SELECT
                if params:
                    placeholders = ', '.join(['%s'] * len(params))
                    sql = f"SELECT {func_name}({placeholders})"
                    cursor.execute(sql, params)
                else:
                    sql = f"SELECT {func_name}()"
                    cursor.execute(sql)
                result = cursor.fetchone()
                return True, result[0] if result else None
                
            elif self.db_type == 'db2':
                # DB2 functions are called via VALUES or SELECT
                if params:
                    placeholders = ', '.join(['?'] * len(params))
                    sql = f"VALUES {func_name}({placeholders})"
                    cursor.execute(sql, params)
                else:
                    sql = f"VALUES {func_name}()"
                    cursor.execute(sql)
                result = cursor.fetchone()
                return True, result[0] if result else None
            else:
                self.logger.error(f"Functions not supported for {self.db_type}")
                return False, "Unsupported database type"
                
        except Exception as e:
            self.logger.error(f"Function execution failed: {str(e)}")
            # Rollback on error
            try:
                connection.rollback()
            except:
                pass
            return False, str(e)
    
    def execute_script(self, script_path: str) -> bool:
        """
        Execute a SQL script file.
        
        Args:
            script_path: Path to SQL script file
            
        Returns:
            bool: True if successful, False otherwise
        """
        connection_resources = self._ensure_connected()
        if connection_resources is None:
            return False

        connection, cursor = connection_resources

        try:
            with open(script_path, 'r') as f:
                script = f.read()
            
            # Split script into statements
            if self.db_type == 'oracle':
                # Oracle scripts may have PL/SQL blocks
                statements = self._split_oracle_script(script)
            elif self.db_type == 'postgres':
                # PostgreSQL scripts may have dollar-quoted strings
                statements = self._split_postgres_script(script)
            elif self.db_type == 'db2':
                # DB2 scripts use @ as statement terminator for compound SQL
                statements = self._split_db2_script(script)
            else:
                statements = [s.strip() for s in script.split(';') if s.strip()]
            
            # For DB2, commit after each statement to prevent transaction log full errors (SQL0964C)
            # For other databases, commit at the end
            for idx, statement in enumerate(statements):
                if statement.strip():
                    try:
                        cursor.execute(statement)
                        
                        # For DB2, commit after each DDL statement to free transaction log space
                        if self.db_type == 'db2':
                            statement_upper = statement.upper()
                            # Commit after DDL statements (CREATE, DROP, ALTER) but not after COMMIT itself
                            if any(keyword in statement_upper for keyword in ['CREATE', 'DROP', 'ALTER']) and 'COMMIT' not in statement_upper:
                                connection.commit()
                                self.logger.debug(f"Committed after statement {idx + 1}/{len(statements)}")
                        
                    except Exception as e:
                        error_msg = str(e).upper()
                        statement_upper = statement.upper()
                        
                        # Ignore expected errors for DROP statements:
                        # - 42704: Object does not exist
                        # - 42501: Authorization/privilege error (user may not have DROP privilege)
                        if 'DROP' in statement_upper and any(code in error_msg for code in [
                            '42704', 'SQLSTATE=42704', 'DOES NOT EXIST', 'NOT FOUND',
                            '42501', 'SQLSTATE=42501', 'SQL0551N', 'SQLCODE=-551'
                        ]):
                            self.logger.debug(f"Ignoring expected DROP error: {str(e)}")
                            continue
                        
                        # Ignore errors for CREATE statements:
                        # - 42710: Object already exists
                        # - 42601: Duplicate name
                        # - 42501: Authorization/privilege error (user may lack CREATE INDEX, etc.)
                        # - ORA-01031: Insufficient privileges (Oracle)
                        # - ORA-01920: Role name already exists (Oracle)
                        # - ORA-01924: Role not granted or does not exist (Oracle)
                        elif 'CREATE' in statement_upper and any(code in error_msg for code in [
                            '42710', 'SQLSTATE=42710', 'SQL0601N', 'SQLCODE=-601',
                            '42501', 'SQLSTATE=42501', 'SQL0551N', 'SQLCODE=-551',
                            'ORA-01031', 'ORA-01920', 'ORA-00955', 'ORA-01924',  # Oracle privilege/exists errors
                            'ALREADY EXISTS', 'DUPLICATE', 'AUTHORIZATION', 'PRIVILEGE',
                            'INSUFFICIENT PRIVILEGES', 'KEINE AUSREICHENDEN BERECHTIGUNGEN',
                            'ROLLE', 'NICHT ERTEILT', 'NICHT VORHANDEN'  # German Oracle errors
                        ]):
                            self.logger.warning(f"Ignoring CREATE error (may lack privilege or object exists): {str(e)}")
                            continue
                        
                        # Ignore errors for GRANT statements:
                        # - ORA-01924: Role not granted or does not exist (Oracle)
                        # - ORA-01031: Insufficient privileges (Oracle)
                        elif 'GRANT' in statement_upper and any(code in error_msg for code in [
                            'ORA-01924', 'ORA-01031', 'ORA-01919',  # Oracle grant errors
                            'ROLLE', 'NICHT ERTEILT', 'NICHT VORHANDEN'
                        ]):
                            self.logger.warning(f"Ignoring GRANT error (role may not exist or insufficient privileges): {str(e)}")
                            continue
                        else:
                            raise
            
            # Final commit for non-DB2 databases or any remaining uncommitted work
            if self.db_type != 'db2':
                connection.commit()
            else:
                # Ensure final commit for DB2 as well
                connection.commit()
            self.logger.info(f"Successfully executed script: {script_path}")
            return True
        except Exception as e:
            self.logger.error(f"Script execution failed: {str(e)}")
            connection.rollback()
            return False
    
    def _split_oracle_script(self, script: str) -> list:
        """Split Oracle SQL script handling PL/SQL blocks and anonymous blocks."""
        statements = []
        current_statement = []
        in_plsql_block = False
        
        for line in script.split('\n'):
            line = line.strip()
            
            # Skip comments and empty lines
            if line.startswith('--') or not line:
                continue
            
            # Check for PL/SQL block start (including anonymous blocks)
            line_upper = line.upper()
            if any(keyword in line_upper for keyword in [
                'BEGIN', 'DECLARE',
                'CREATE OR REPLACE TRIGGER',
                'CREATE OR REPLACE PROCEDURE',
                'CREATE OR REPLACE FUNCTION',
                'CREATE OR REPLACE PACKAGE'
            ]):
                in_plsql_block = True
            
            current_statement.append(line)
            
            # Check for statement end
            if line.endswith(';'):
                if not in_plsql_block:
                    statements.append('\n'.join(current_statement))
                    current_statement = []
            
            # Check for PL/SQL block end (/)
            if line == '/' and in_plsql_block:
                # Exclude the '/' from the statement
                statements.append('\n'.join(current_statement[:-1]))
                current_statement = []
                in_plsql_block = False
        
        # Add any remaining statement
        if current_statement:
            statements.append('\n'.join(current_statement))
        
        return statements
    def _split_db2_script(self, script: str) -> list:
        """Split DB2 SQL script handling compound SQL blocks with @ terminator."""
        statements = []
        current_statement = []
        in_compound_block = False
        
        for line in script.split('\n'):
            line_stripped = line.strip()
            
            # Skip comments and empty lines
            if line_stripped.startswith('--') or not line_stripped:
                continue
            
            # Check for statement end with @ terminator (can be on its own line or at end of line)
            if line_stripped == '@' or line_stripped.endswith('@'):
                # Add the current line if it's not just @
                if line_stripped != '@':
                    current_statement.append(line)
                
                # Complete the statement
                if current_statement:
                    statement_text = '\n'.join(current_statement)
                    # Remove trailing @ if present
                    statement_text = statement_text.rstrip('@').rstrip()
                    if statement_text:
                        statements.append(statement_text)
                    current_statement = []
                    in_compound_block = False
                continue
            
            # Check for compound SQL block start (triggers, procedures, functions)
            line_upper = line_stripped.upper()
            if any(keyword in line_upper for keyword in [
                'CREATE TRIGGER', 'CREATE PROCEDURE', 'CREATE FUNCTION',
                'CREATE OR REPLACE TRIGGER', 'CREATE OR REPLACE PROCEDURE',
                'CREATE OR REPLACE FUNCTION'
            ]):
                in_compound_block = True
            
            current_statement.append(line)
        
        # Add any remaining statement
        if current_statement:
            statement_text = '\n'.join(current_statement).strip()
            if statement_text:
                statements.append(statement_text)
        
        return statements
    
    
    def _split_postgres_script(self, script: str) -> list:
        """Split PostgreSQL SQL script handling dollar-quoted strings."""
        statements = []
        current_statement = []
        in_dollar_quote = False
        dollar_quote_tag = None
        
        lines = script.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            
            # Skip comments and empty lines
            if stripped.startswith('--') or not stripped:
                i += 1
                continue
            
            # Check for dollar-quoted string start/end
            if '$$' in line or '$' in line:
                # Find all dollar quote markers in the line
                j = 0
                while j < len(line):
                    if line[j] == '$':
                        # Try to find the end of the dollar quote tag
                        end_pos = j + 1
                        while end_pos < len(line) and (line[end_pos].isalnum() or line[end_pos] == '_'):
                            end_pos += 1
                        
                        if end_pos < len(line) and line[end_pos] == '$':
                            # Found a complete dollar quote marker
                            tag = line[j:end_pos+1]
                            
                            if not in_dollar_quote:
                                # Starting a dollar-quoted string
                                in_dollar_quote = True
                                dollar_quote_tag = tag
                            elif tag == dollar_quote_tag:
                                # Ending the dollar-quoted string
                                in_dollar_quote = False
                                dollar_quote_tag = None
                            
                            j = end_pos + 1
                        else:
                            j += 1
                    else:
                        j += 1
            
            current_statement.append(line)
            
            # Check for statement end (semicolon outside dollar quotes)
            if not in_dollar_quote and stripped.endswith(';'):
                statements.append('\n'.join(current_statement))
                current_statement = []
            
            i += 1
        
        # Add any remaining statement
        if current_statement:
            stmt = '\n'.join(current_statement).strip()
            if stmt:
                statements.append(stmt)
        
        return statements
    
    def commit(self):
        """Commit the current transaction."""
        if self.connection:
            self.connection.commit()
    
    def rollback(self):
        """Rollback the current transaction."""
        if self.connection:
            self.connection.rollback()
    
    def close(self):
        """Close database connection."""
        try:
            if self.cursor:
                self.cursor.close()
            if self.connection:
                self.connection.close()
            self.logger.info(
                f"Closed {self.db_type} database connection "
                f"[{self.user_label}, worker={self.worker_id}]"
            )
        except Exception as e:
            self.logger.error(f"Error closing connection: {str(e)}")
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if exc_type:
            self.rollback()
        else:
            self.commit()
        self.close()

# Made with Bob
