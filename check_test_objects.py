#!/usr/bin/env python3
"""Check what test objects exist in the database."""

import argparse
import json

import psycopg2

parser = argparse.ArgumentParser(description='List leftover test objects in the PostgreSQL database.')
parser.add_argument('--config', default='config/config.json',
                    help='Path to the configuration file (default: config/config.json)')
parser.add_argument('--connection', default='postgres',
                    help='Name of a PostgreSQL connection in the "databases" section (default: postgres)')
args = parser.parse_args()

# Connection data comes from the configuration file, never from this script
with open(args.config, 'r') as config_file:
    databases = json.load(config_file).get('databases', {})
if args.connection not in databases:
    raise SystemExit(f"Connection '{args.connection}' not found in {args.config}. "
                     f"Available: {', '.join(databases) or 'none'}")
pg = databases[args.connection]

conn = psycopg2.connect(
    host=pg['host'],
    port=pg.get('port', 5432),
    database=pg['database'],
    user=pg['username'],
    password=pg['password']
)

cursor = conn.cursor()

print("=" * 80)
print("CHECKING TEST OBJECTS IN POSTGRESQL")
print("=" * 80)

# Check for test tables
print("\n1. Test Tables:")
cursor.execute("""
    SELECT tablename 
    FROM pg_tables 
    WHERE schemaname = 'public' 
    AND tablename LIKE 'test_table_%'
    ORDER BY tablename
""")
tables = cursor.fetchall()
print(f"   Found {len(tables)} test tables")
if tables:
    for i, (table,) in enumerate(tables[:10], 1):
        print(f"   {i}. {table}")
    if len(tables) > 10:
        print(f"   ... and {len(tables) - 10} more")

# Check for test views
print("\n2. Test Views:")
cursor.execute("""
    SELECT viewname 
    FROM pg_views 
    WHERE schemaname = 'public' 
    AND viewname LIKE 'test_view_%'
    ORDER BY viewname
""")
views = cursor.fetchall()
print(f"   Found {len(views)} test views")
if views:
    for i, (view,) in enumerate(views[:10], 1):
        print(f"   {i}. {view}")
    if len(views) > 10:
        print(f"   ... and {len(views) - 10} more")

# Check for test indexes
print("\n3. Test Indexes:")
cursor.execute("""
    SELECT indexname 
    FROM pg_indexes 
    WHERE schemaname = 'public' 
    AND indexname LIKE 'test_idx_%'
    ORDER BY indexname
""")
indexes = cursor.fetchall()
print(f"   Found {len(indexes)} test indexes")
if indexes:
    for i, (idx,) in enumerate(indexes[:10], 1):
        print(f"   {i}. {idx}")
    if len(indexes) > 10:
        print(f"   ... and {len(indexes) - 10} more")

# Check for test roles
print("\n4. Test Roles:")
cursor.execute("""
    SELECT rolname 
    FROM pg_roles 
    WHERE rolname LIKE 'test_role_%'
    ORDER BY rolname
""")
roles = cursor.fetchall()
print(f"   Found {len(roles)} test roles")
if roles:
    for i, (role,) in enumerate(roles[:10], 1):
        print(f"   {i}. {role}")
    if len(roles) > 10:
        print(f"   ... and {len(roles) - 10} more")

# Check for test users
print("\n5. Test Users:")
cursor.execute("""
    SELECT rolname 
    FROM pg_roles 
    WHERE rolname LIKE 'test_user_%'
    ORDER BY rolname
""")
users = cursor.fetchall()
print(f"   Found {len(users)} test users")
if users:
    for i, (user,) in enumerate(users[:10], 1):
        print(f"   {i}. {user}")
    if len(users) > 10:
        print(f"   ... and {len(users) - 10} more")

print("\n" + "=" * 80)
total = len(tables) + len(views) + len(indexes) + len(roles) + len(users)
print(f"TOTAL TEST OBJECTS: {total}")
print("=" * 80)

cursor.close()
conn.close()

# Made with Bob
