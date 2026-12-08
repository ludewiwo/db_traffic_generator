"""
Oracle encrypted connection test — thick mode with NNE.
Requires Oracle Instant Client libs (extracted from RPM).
Usage: python test_oracle_encrypted.py [path/to/config.json]
"""

import json
import sys
import os

try:
    import oracledb
except ImportError:
    print("ERROR: oracledb not installed. Run: pip install oracledb")
    sys.exit(1)

# Connection data comes from the configuration file, never from this script
CONFIG_PATH = sys.argv[1] if len(sys.argv) > 1 else "config/config.json"
with open(CONFIG_PATH, "r") as config_file:
    _oracle = json.load(config_file)["databases"]["oracle"]

HOST         = _oracle["host"]
PORT         = _oracle.get("port", 1521)
SERVICE_NAME = _oracle["service_name"]
USERNAME     = _oracle["username"]
PASSWORD     = _oracle["password"]

INSTANT_CLIENT_FALLBACK = os.path.expanduser(
    "~/oracle-instant/usr/lib/oracle/23/client64/lib"
)

# ── Init thick mode ───────────────────────────────────────────────────────────
print("=" * 60)
print("Oracle Encrypted Connection Test (thick mode / NNE)")
print(f"  Target        : {HOST}:{PORT}/{SERVICE_NAME}")
print("=" * 60)

# Ensure the fallback lib dir is on LD_LIBRARY_PATH so the dynamic linker
# can resolve intra-library dependencies (libnnz.so, libclntshcore.so, etc.)
# when LD_LIBRARY_PATH was not set before the process started.
_current_ld = os.environ.get("LD_LIBRARY_PATH", "")
if INSTANT_CLIENT_FALLBACK not in _current_ld:
    os.environ["LD_LIBRARY_PATH"] = f"{INSTANT_CLIENT_FALLBACK}:{_current_ld}"

try:
    oracledb.init_oracle_client(lib_dir=INSTANT_CLIENT_FALLBACK)
except Exception as e:
    print(f"[FAIL] Could not init thick mode: {e}")
    sys.exit(1)

print(f"[OK] Thick mode initialised  thin={oracledb.is_thin_mode()}")

# ── Connection ────────────────────────────────────────────────────────────────
try:
    conn = oracledb.connect(
        user=USERNAME,
        password=PASSWORD,
        host=HOST,
        port=PORT,
        service_name=SERVICE_NAME,
    )
    print(f"[OK] Connected  driver={oracledb.__version__}")
except Exception as e:
    print(f"[FAIL] Connection error: {e}")
    sys.exit(1)

cur = conn.cursor()
errors = 0

# ── Test 1: Basic query ───────────────────────────────────────────────────────
print("\n-- Test 1: Basic query")
try:
    cur.execute("SELECT 'hello from oracle' FROM dual")
    print(f"  [OK] {cur.fetchone()[0]}")
except Exception as e:
    print(f"  [FAIL] {e}"); errors += 1

# ── Test 2: Server version ────────────────────────────────────────────────────
print("\n-- Test 2: Server version")
try:
    cur.execute("SELECT banner FROM v$version WHERE rownum = 1")
    print(f"  [OK] {cur.fetchone()[0]}")
except Exception as e:
    print(f"  [FAIL] {e}"); errors += 1

# ── Test 3: Encryption banners for THIS session ───────────────────────────────
print("\n-- Test 3: Encryption banners for this session")
try:
    cur.execute("""
        SELECT network_service_banner
        FROM   v$session_connect_info
        WHERE  sid = SYS_CONTEXT('USERENV','SID')
        ORDER  BY network_service_banner
    """)
    rows = cur.fetchall()
    if rows:
        found_encrypt = False
        for (banner,) in rows:
            is_enc = any(k in banner.upper()
                         for k in ("ENCRYPT", "AES", "SHA", "TLS", "SSL", "CHECKSUM"))
            tag = "[ENC]" if is_enc else "     "
            print(f"  {tag} {banner}")
            if is_enc:
                found_encrypt = True
        if not found_encrypt:
            print("  [WARN] No encryption banner found — server may not have NNE REQUIRED")
            errors += 1
    else:
        print("  [WARN] No rows — user may lack SELECT on v$session_connect_info")
        errors += 1
except Exception as e:
    print(f"  [WARN] {e}")
    errors += 1

# ── Test 4: Session context ───────────────────────────────────────────────────
print("\n-- Test 4: Session context")
try:
    cur.execute("""
        SELECT SYS_CONTEXT('USERENV','SESSION_USER')       AS usr,
               SYS_CONTEXT('USERENV','DB_NAME')            AS db,
               SYS_CONTEXT('USERENV','NETWORK_PROTOCOL')   AS protocol,
               SYS_CONTEXT('USERENV','IP_ADDRESS')         AS client_ip
        FROM dual
    """)
    row = cur.fetchone()
    print(f"  [OK] user={row[0]}  db={row[1]}  protocol={row[2]}  client_ip={row[3]}")
except Exception as e:
    print(f"  [FAIL] {e}"); errors += 1

# ── Test 5: DML round-trip ────────────────────────────────────────────────────
print("\n-- Test 5: DML round-trip (INSERT / SELECT / rollback)")
try:
    cur.execute("""
        CREATE GLOBAL TEMPORARY TABLE encrypt_test_tmp (
            id   NUMBER PRIMARY KEY,
            msg  VARCHAR2(100)
        ) ON COMMIT DELETE ROWS
    """)
    conn.commit()
except Exception:
    pass  # table may already exist

try:
    cur.execute("INSERT INTO encrypt_test_tmp VALUES (1, 'encrypted traffic test')")
    cur.execute("SELECT msg FROM encrypt_test_tmp WHERE id = 1")
    val = cur.fetchone()[0]
    conn.rollback()
    print(f"  [OK] Round-trip value: '{val}'")
except Exception as e:
    conn.rollback()
    print(f"  [FAIL] {e}"); errors += 1

# ── Teardown ──────────────────────────────────────────────────────────────────
cur.close()
conn.close()

print("\n" + "=" * 60)
if errors == 0:
    print("ALL TESTS PASSED — encrypted connection confirmed")
else:
    print(f"COMPLETED WITH {errors} WARNING(S)")
print("=" * 60)
