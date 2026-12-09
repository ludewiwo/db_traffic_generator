#!/usr/bin/env python3
"""Manually run cleanup to remove existing test objects."""

import argparse
import json
import logging
import sys
from src.db_connector import DatabaseConnector
from src.sql_generator import SQLGenerator

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

parser = argparse.ArgumentParser(description='Remove leftover test objects from a database.')
parser.add_argument('--config', default='config/config.json',
                    help='Path to the configuration file (default: config/config.json)')
parser.add_argument('--database', '--connection', dest='connection', default='postgres',
                    help='Name of the connection in the "databases" section of the configuration '
                         '(default: postgres)')
args = parser.parse_args()

# Connection data comes from the configuration file, never from this script
with open(args.config, 'r') as config_file:
    databases = json.load(config_file).get('databases', {})
if args.connection not in databases:
    sys.exit(f"Connection '{args.connection}' not found in {args.config}. "
             f"Available: {', '.join(databases) or 'none'}")
db_config = databases[args.connection]
# The optional "type" setting selects oracle, postgres or db2 (default: the connection name)
db_type = str(db_config.get('type') or args.connection).lower()
if db_type not in ('oracle', 'postgres', 'db2'):
    sys.exit(f"Connection '{args.connection}' has unsupported database type '{db_type}'")

logger.info("=" * 80)
logger.info("MANUAL CLEANUP OF TEST OBJECTS")
logger.info("=" * 80)

try:
    # Create connector
    connector = DatabaseConnector(db_type, db_config)
    
    if connector.connect():
        logger.info(f"Connected to connection {args.connection} ({db_type})")
        
        # Populate the tracking lists by querying the database
        logger.info("\nQuerying database for existing test objects...")
        
        # Catalog queries for leftover tables and roles (users are found by the cleanup itself)
        discovery_queries = {
            'postgres': (
                "SELECT tablename FROM pg_tables WHERE schemaname = current_schema() "
                "AND tablename LIKE 'test_table_%'",
                "SELECT rolname FROM pg_roles WHERE rolname LIKE 'test_role_%'"),
            'oracle': (
                "SELECT table_name FROM user_tables WHERE table_name LIKE 'TEST_TABLE_%'",
                "SELECT role FROM dba_roles WHERE role LIKE 'TEST_ROLE_%'"),
            'db2': (
                "SELECT tabname FROM syscat.tables WHERE tabschema = CURRENT SCHEMA "
                "AND type = 'T' AND tabname LIKE 'TEST_TABLE_%'",
                "SELECT rolename FROM syscat.roles WHERE rolename LIKE 'TEST_ROLE_%'"),
        }
        tables_sql, roles_sql = discovery_queries[db_type]

        success, result = connector.execute_sql(tables_sql)
        if success and result:
            SQLGenerator._created_tables[args.connection] = [row[0] for row in result]
            logger.info(f"Found {len(result)} test tables")

        success, result = connector.execute_sql(roles_sql)
        if success and result:
            SQLGenerator._created_roles[args.connection] = [row[0] for row in result]
            logger.info(f"Found {len(result)} test roles")

        # Test users are discovered from the catalog by cleanup_all_test_objects itself
        
        # Run cleanup
        logger.info("\nStarting cleanup...")
        cleanup_stats = SQLGenerator.cleanup_all_test_objects(
            connector,
            db_type,
            logger,
            args.connection
        )
        
        # Report results
        total_dropped = (cleanup_stats['tables'] + cleanup_stats['views'] + 
                        cleanup_stats['indexes'] + cleanup_stats['roles'] + 
                        cleanup_stats['users'])
        
        logger.info("\n" + "=" * 80)
        logger.info(f"CLEANUP COMPLETED - Removed {total_dropped} test objects")
        logger.info("=" * 80)
        
        connector.close()
        sys.exit(0)
    else:
        logger.error("Failed to connect to database")
        sys.exit(1)
        
except Exception as e:
    logger.error(f"Cleanup failed: {str(e)}", exc_info=True)
    sys.exit(1)

# Made with Bob
