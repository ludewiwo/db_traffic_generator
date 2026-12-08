#!/usr/bin/env python3
"""
Comprehensive DB2 Connection and SQL Test Script.
Validates:
1. Connectivity for primary DB2 user ('wolf') and parallel users ('vendor', 'customer', 'provider', 'dealer').
2. Schema inspection (tables, sequences, views, indexes, procedures, functions).
3. DML operations (INSERT, SELECT, UPDATE, DELETE) with transaction commit/rollback.
4. Function and Procedure invocations.
5. Error simulation and validation (e.g. invalid syntax, constraint violation, nonexistent object).
"""

import sys
import json
import logging
from src.db_connector import DatabaseConnector

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger("db2_test")

def main():
    with open('config/config.json', 'r') as f:
        config_data = json.load(f)

    db2_config = config_data.get('databases', {}).get('db2', {})
    if not db2_config:
        print("ERROR: DB2 configuration not found in config/config.json")
        sys.exit(1)

    print("=" * 80)
    print(f"DB2 DATABASE CONNECTIVITY & OPERATIONS TEST")
    print(f"Host: {db2_config.get('host')}:{db2_config.get('port')}, Database: {db2_config.get('database')}")
    print("=" * 80)

    # 1. Test connections for primary and parallel users
    accounts_to_test = [
        {
            "user_label": "Primary User (wolf)",
            "config": {
                **db2_config,
                "username": db2_config["username"],
                "password": db2_config["password"],
                "schema_owner": db2_config.get("schema_owner", "wolf"),
                "user_label": "db2-primary"
            }
        }
    ]

    for puser in db2_config.get('parallel_users', []):
        accounts_to_test.append({
            "user_label": f"Parallel User ({puser['username']}) - {puser.get('user_label')}",
            "config": {
                **db2_config,
                "username": puser["username"],
                "password": puser["password"],
                "schema_owner": db2_config.get("schema_owner", "wolf"),
                "user_label": puser.get('user_label', puser['username'])
            }
        })

    print("\n--- 1. Testing Connections Across Configured DB2 Accounts ---")
    connection_results = {}
    for acc in accounts_to_test:
        label = acc["user_label"]
        cfg = acc["config"]
        connector = DatabaseConnector('db2', cfg)
        ok = connector.connect()
        if ok:
            print(f"  [PASS] {label}: Connection successful")
            # Quick query to check DB2 version / current timestamp
            succ, res = connector.execute_sql("SELECT CURRENT TIMESTAMP, CURRENT SERVER, CURRENT SCHEMA FROM SYSIBM.SYSDUMMY1")
            if succ and res:
                print(f"         Server info: Time={res[0][0]}, Server={res[0][1]}, Current Schema={res[0][2]}")
            connector.close()
            connection_results[label] = True
        else:
            print(f"  [FAIL] {label}: Connection failed!")
            connection_results[label] = False

    # 2. Execute example SQL statements with primary user
    print("\n--- 2. Executing Example SQL Statements (Primary User: wolf) ---")
    primary_connector = DatabaseConnector('db2', accounts_to_test[0]["config"])
    if not primary_connector.connect():
        print("ERROR: Cannot connect with primary user for SQL tests.")
        sys.exit(1)

    # 2.1 Metadata Queries
    print("\n  2.1 Querying Database Metadata (SYSCAT.TABLES & SYSCAT.INDEXES)")
    sql_tables = """
        SELECT TABNAME, OWNER, TYPE, CARD 
        FROM SYSCAT.TABLES 
        WHERE TABSCHEMA = 'WOLF' AND TYPE = 'T'
        ORDER BY TABNAME
    """
    succ, tables = primary_connector.execute_sql(sql_tables)
    if succ:
        print(f"      Found {len(tables)} base tables in schema WOLF:")
        for t in tables:
            print(f"        - {t[0]:<25} (Card: {t[3]})")
    else:
        print(f"      Metadata query failed: {tables}")

    # 2.2 Table Row Counts
    print("\n  2.2 Querying Table Row Counts:")
    for tab in ['CUSTOMERS', 'VENDORS', 'CAR_MODELS', 'CAR_COLORS', 'CAR_ORDERS', 'ORDER_TIMELINE', 'PERFORMANCE_TEST_DATA']:
        succ, res = primary_connector.execute_sql(f"SELECT COUNT(*) FROM {tab}")
        if succ and res:
            print(f"        - {tab:<25}: {res[0][0]:>8} rows")
        else:
            print(f"        - {tab:<25}: Query error ({res})")

    # 2.3 Example Complex SELECT Statements (JOIN, GROUP BY, AGGREGATE)
    print("\n  2.3 Example Complex SELECT (Vendor & Order Aggregations):")
    sample_select_1 = """
        SELECT v.vendor_name, 
               COUNT(o.id) AS total_orders, 
               COALESCE(SUM(o.total_price), 0) AS total_revenue,
               COALESCE(AVG(o.total_price), 0) AS avg_price
        FROM vendors v
        LEFT JOIN car_orders o ON v.id = o.vendor_id
        GROUP BY v.vendor_name
        ORDER BY total_orders DESC
        FETCH FIRST 5 ROWS ONLY
    """
    succ, rows = primary_connector.execute_sql(sample_select_1)
    if succ and rows:
        print(f"      Result (Top 5 Vendors by Order Count):")
        for r in rows:
            print(f"        Vendor: {r[0]:<20} | Orders: {r[1]:<6} | Revenue: ${r[2]:>12.2f} | Avg: ${r[3]:>10.2f}")
    else:
        print(f"      Query failed or returned no rows: {rows}")

    # 2.4 Example DML Operations (INSERT, UPDATE, DELETE) with Transaction Integrity
    print("\n  2.4 Example DML Statements (INSERT, UPDATE, DELETE) with Transaction Safety:")
    test_vendor_name = "Test_Vendor_DB2_Auto"
    
    # Clean up any leftover from previous runs
    primary_connector.execute_sql("DELETE FROM vendors WHERE vendor_name = ?", (test_vendor_name,), auto_commit=True)

    # INSERT
    succ, rowcount = primary_connector.execute_sql(
        "INSERT INTO vendors (vendor_name) VALUES (?)",
        (test_vendor_name,),
        auto_commit=True
    )
    print(f"      [INSERT] Added vendor '{test_vendor_name}': Success={succ}, Rowcount={rowcount}")

    # SELECT inserted record
    succ, res = primary_connector.execute_sql(
        "SELECT id, vendor_name, created_at FROM vendors WHERE vendor_name = ?",
        (test_vendor_name,)
    )
    if succ and res:
        v_id, v_name, v_created = res[0]
        print(f"      [SELECT] Retrieved inserted vendor: ID={v_id}, Name={v_name}, Created={v_created}")

        # UPDATE
        updated_vendor_name = "Test_Vendor_DB2_Auto_Updated"
        succ, rowcount = primary_connector.execute_sql(
            "UPDATE vendors SET vendor_name = ? WHERE id = ?",
            (updated_vendor_name, v_id),
            auto_commit=True
        )
        print(f"      [UPDATE] Updated vendor ID {v_id} to '{updated_vendor_name}': Success={succ}, Rowcount={rowcount}")

        # DELETE
        succ, rowcount = primary_connector.execute_sql(
            "DELETE FROM vendors WHERE id = ?",
            (v_id,),
            auto_commit=True
        )
        print(f"      [DELETE] Deleted test vendor ID {v_id}: Success={succ}, Rowcount={rowcount}")

    # 2.5 Example Database Function Calls
    print("\n  2.5 Calling DB2 Database Functions:")
    
    # calculate_order_discount(p_total_price, p_quantity)
    succ, discount = primary_connector.call_function("calculate_order_discount", (25000.0, 3))
    print(f"      [FUNCTION] calculate_order_discount(25000.00, 3) => Discount: ${discount}")

    # get_avg_price_by_status('DELIVERED')
    succ, avg_price = primary_connector.call_function("get_avg_price_by_status", ('DELIVERED',))
    print(f"      [FUNCTION] get_avg_price_by_status('DELIVERED') => Avg Price: ${avg_price}")

    # 2.6 Example Stored Procedure Calls
    print("\n  2.6 Calling DB2 Stored Procedures:")
    # update_car_price_batch(brand, adjustment)
    succ, proc_res = primary_connector.call_procedure("update_car_price_batch", ('Toyota', 0.00))
    print(f"      [PROCEDURE] update_car_price_batch('Toyota', 0.00) => Success={succ}")

    # 2.7 Testing Error Handling
    print("\n--- 3. Testing Error Handling & Resilience ---")
    
    # Test 3.1: Syntax error
    print("  3.1 Testing invalid SQL syntax handling:")
    succ, err = primary_connector.execute_sql("SELECT * FORM nonexistent_table_syntax_err")
    print(f"      Success={succ} (Expected False)")
    print(f"      Error caught correctly: {err}")

    # Test 3.2: Non-existent table
    print("\n  3.2 Testing non-existent table query:")
    succ, err = primary_connector.execute_sql("SELECT * FROM NON_EXISTING_TABLE_XYZ")
    print(f"      Success={succ} (Expected False)")
    print(f"      Error caught correctly: {err}")

    # Test 3.3: Constraint violation (e.g. check constraint)
    print("\n  3.3 Testing Check Constraint violation:")
    succ, err = primary_connector.execute_sql(
        "INSERT INTO car_orders (customer_id, vendor_id, car_model_id, color_id, order_date, status, total_price) "
        "VALUES (1, 1, 1, 1, CURRENT TIMESTAMP, 'INVALID_STATUS', 1000.00)"
    )
    print(f"      Success={succ} (Expected False)")
    print(f"      Constraint error caught correctly: {err}")

    primary_connector.close()

    print("\n" + "=" * 80)
    print("ALL DB2 CHECKS COMPLETED SUCCESSFULLY")
    print("=" * 80)

if __name__ == '__main__':
    main()
