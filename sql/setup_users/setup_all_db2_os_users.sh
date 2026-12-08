#!/bin/bash

# DB2 OS User Creation Script
# Run this script as root or a user with sudo privileges
# This creates OS users for DB2 database access
# Part 1 of 2: OS User Creation
# Generated from config.json

set -e  # Exit on error

echo "================================================================================"
echo "DB2 OS User Creation for Database Traffic Generator"
echo "================================================================================"
echo "This script will create OS users for:"
echo "  - Primary user: wolf"
echo "  - Parallel users: vendor, customer, provider, dealer, showuser"
echo "================================================================================"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "ERROR: This script must be run as root or with sudo"
    echo "Usage: sudo bash setup_all_db2_os_users.sh"
    exit 1
fi

# Configuration
# Password is taken from the environment or asked for; it is not stored in this script
if [ -z "${USER_PASSWORD:-}" ]; then
    read -r -s -p "Password for the OS users: " USER_PASSWORD
    echo ""
fi
if [ -z "$USER_PASSWORD" ]; then
    echo "ERROR: empty password"
    exit 1
fi
PRIMARY_USER="wolf"
PARALLEL_USERS=(vendor customer provider dealer showuser)

echo "Configuration:"
echo "  Primary User: $PRIMARY_USER"
echo "  Parallel Users: ${PARALLEL_USERS[*]}"
echo ""

# ============================================================================
# CREATE PRIMARY OS USER
# ============================================================================

echo ""
echo "[1/2] Creating Primary OS User"
echo "================================================================================"

echo "Creating OS user: $PRIMARY_USER"
if id "$PRIMARY_USER" &>/dev/null; then
    echo "  User $PRIMARY_USER already exists"
    echo "  Resetting password..."
    echo "$PRIMARY_USER:$USER_PASSWORD" | chpasswd
    echo "  Password updated for $PRIMARY_USER"
else
    useradd -m -s /bin/bash "$PRIMARY_USER"
    echo "$PRIMARY_USER:$USER_PASSWORD" | chpasswd
    echo "  OS user $PRIMARY_USER created successfully"
fi

# ============================================================================
# CREATE PARALLEL OS USERS
# ============================================================================

echo ""
echo "[2/2] Creating Parallel OS Users"
echo "================================================================================"

for user in "${PARALLEL_USERS[@]}"; do
    echo "Creating OS user: $user"
    
    if id "$user" &>/dev/null; then
        echo "  User $user already exists"
        echo "  Resetting password..."
        echo "$user:$USER_PASSWORD" | chpasswd
        echo "  Password updated for $user"
    else
        useradd -m -s /bin/bash "$user"
        echo "$user:$USER_PASSWORD" | chpasswd
        echo "  OS user $user created successfully"
    fi
done

echo ""
echo "================================================================================"
echo "OS User Creation Completed Successfully!"
echo "================================================================================"
echo ""
echo "OS Users Created:"
echo "  Primary:  $PRIMARY_USER"
echo "  Parallel: ${PARALLEL_USERS[*]}"
echo ""
echo "All users have the password you entered"
echo ""
echo "Next Steps:"
echo "  1. Run the DB2 SQL permissions script as db2inst1:"
echo "     su - db2inst1"
echo "     db2 -tvf sql/setup_users/setup_all_db2_permissions.sql"
echo ""
echo "  2. Or run it directly:"
echo "     su - db2inst1 -c 'db2 -tvf sql/setup_users/setup_all_db2_permissions.sql'"
echo ""
echo "================================================================================"
echo ""

# Verify OS users were created
echo "Verifying OS users:"
echo ""
for user in "$PRIMARY_USER" "${PARALLEL_USERS[@]}"; do
    if id "$user" &>/dev/null; then
        echo "  ✓ $user (UID: $(id -u $user), Home: $(eval echo ~$user))"
    else
        echo "  ✗ $user (NOT FOUND)"
    fi
done
echo ""
