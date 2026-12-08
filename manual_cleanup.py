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
parser.add_argument('--database', choices=['postgres', 'oracle', 'db2'], default='postgres',
                    help='Database section of the configuration to clean up (default: postgres)')
args = parser.parse_args()

# Connection data comes from the configuration file, never from this script
with open(args.config, 'r') as config_file:
    db_config = json.load(config_file)['databases'][args.database]

logger.info("=" * 80)
logger.info("MANUAL CLEANUP OF TEST OBJECTS")
logger.info("=" * 80)

try:
    # Create connector
    connector = DatabaseConnector(args.database, db_config)
    
    if connector.connect():
        logger.info(f"Connected to {args.database} database")
        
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
        tables_sql, roles_sql = discovery_queries[args.database]

        success, result = connector.execute_sql(tables_sql)
        if success and result:
            SQLGenerator._created_tables = [row[0] for row in result]
            logger.info(f"Found {len(SQLGenerator._created_tables)} test tables")

        success, result = connector.execute_sql(roles_sql)
        if success and result:
            SQLGenerator._created_roles = [row[0] for row in result]
            logger.info(f"Found {len(SQLGenerator._created_roles)} test roles")

        # Test users are discovered from the catalog by cleanup_all_test_objects itself
        
        # Run cleanup
        logger.info("\nStarting cleanup...")
        cleanup_stats = SQLGenerator.cleanup_all_test_objects(
            connector,
            args.database,
            logger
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
