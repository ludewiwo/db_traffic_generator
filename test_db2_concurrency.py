#!/usr/bin/env python3
"""
Test concurrent multi-user execution on DB2.
Spawns threads using primary and parallel accounts to execute concurrent SELECT and DML operations.
"""

import json
import logging
import threading
import time
from src.db_connector import DatabaseConnector

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] (%(threadName)s) %(message)s'
)
logger = logging.getLogger("db2_concurrency_test")

def worker_task(user_label, user_config, iterations=5):
    connector = DatabaseConnector('db2', user_config)
    if not connector.connect():
        logger.error(f"Failed to connect: {user_label}")
        return

    logger.info(f"Connected successfully as {user_label}")
    try:
        for i in range(iterations):
            # 1. Read vendor summary
            succ, res = connector.execute_sql("SELECT COUNT(*), MAX(id) FROM vendors")
            if not succ:
                logger.error(f"[{user_label}] SELECT failed: {res}")
            
            # 2. Call discount function
            succ, disc = connector.call_function("calculate_order_discount", (15000.0 + i * 500, (i % 3) + 1))
            if not succ:
                logger.error(f"[{user_label}] Function call failed: {disc}")

            # 3. Small sleep to interleave
            time.sleep(0.05)
        logger.info(f"Completed {iterations} iterations successfully.")
    finally:
        connector.close()

def main():
    with open('config/config.json', 'r') as f:
        config_data = json.load(f)

    db2_config = config_data.get('databases', {}).get('db2', {})
    
    threads = []
    
    # Primary user
    cfg_primary = {
        **db2_config,
        "username": db2_config["username"],
        "password": db2_config["password"],
        "schema_owner": db2_config.get("schema_owner", "wolf"),
        "user_label": "db2-primary"
    }
    t = threading.Thread(target=worker_task, args=("Primary (wolf)", cfg_primary), name="Thread-wolf")
    threads.append(t)

    # Parallel users
    for puser in db2_config.get('parallel_users', []):
        cfg = {
            **db2_config,
            "username": puser["username"],
            "password": puser["password"],
            "schema_owner": db2_config.get("schema_owner", "wolf"),
            "user_label": puser.get('user_label', puser['username'])
        }
        t = threading.Thread(
            target=worker_task,
            args=(f"User ({puser['username']})", cfg),
            name=f"Thread-{puser['username']}"
        )
        threads.append(t)

    logger.info(f"Starting {len(threads)} concurrent DB2 threads...")
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    logger.info("All concurrent DB2 threads completed successfully.")

if __name__ == '__main__':
    main()
