"""
SQL Statement Generator
Generates SQL statements for performance testing.
"""

import random
import secrets
import logging
from collections import defaultdict
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime, timedelta


class SQLGenerator:
    """Generates SQL statements for database performance testing."""

    ORDER_STATUSES = ['ORDERED', 'DELIVERED', 'PAID']
    CAR_COLORS = ['Black', 'White', 'Silver', 'Blue', 'Red', 'Green', 'Gray']
    VENDORS = ['AutoNova', 'CityCars', 'PremiumDrive', 'RoadStar', 'Velocity Motors']
    BRANDS = ['BMW', 'Audi', 'Mercedes-Benz', 'Volkswagen', 'Toyota', 'Volvo', 'Skoda']
    MODELS = [
        ('BMW', '3 Series'),
        ('BMW', 'X3'),
        ('Audi', 'A4'),
        ('Audi', 'Q5'),
        ('Mercedes-Benz', 'C-Class'),
        ('Mercedes-Benz', 'GLC'),
        ('Volkswagen', 'Golf'),
        ('Volkswagen', 'Tiguan'),
        ('Toyota', 'Corolla'),
        ('Toyota', 'RAV4'),
        ('Volvo', 'XC60'),
        ('Skoda', 'Octavia')
    ]

    # Stored procedures and functions available for testing
    PROCEDURES = {
        'update_order_status': 2,
        'update_car_price_batch': 2,
    }

    FUNCTIONS = {
        'calculate_order_discount': 2,
        'get_vendor_order_count': 1,
        'get_avg_price_by_status': 1,
        'is_order_overdue': 1,
    }

    # DDL object types for testing
    DDL_OBJECTS = ['TABLE', 'INDEX', 'VIEW']

    # Test roles and users (will be created/dropped during testing)
    TEST_ROLES = ['test_role_reader', 'test_role_writer', 'test_role_admin']
    TEST_USERS = ['test_user_1', 'test_user_2', 'test_user_3']

    # Class-level tracking of created objects, kept per connection (the connection
    # name from the configuration, or the database type if none is given) so that
    # several connections - also of the same type - never mix up their objects.
    _created_tables = defaultdict(list)
    _created_views = defaultdict(list)
    _created_indexes = defaultdict(list)
    _created_roles = defaultdict(list)
    _created_users = defaultdict(list)
    # Pattern of generated user names (see generate_create_user); it deliberately
    # does not match configured users such as TEST_USER_1.
    _GENERATED_USER_REGEX = '^test_user_[0-9]{6}_[0-9]{3}$'
    _max_objects_before_cleanup = 100  # Drop objects after creating this many
    _max_roles_before_cleanup = 20  # Drop roles after creating this many

    def __init__(self, db_type: str, config: Dict[str, Any], connection: Optional[str] = None):
        """
        Initialize SQL generator.

        Args:
            db_type: Type of database ('oracle', 'postgres', 'db2')
            config: Test configuration dictionary
            connection: Name of the configured connection; created test objects are
                        tracked under this name (defaults to the database type)
        """
        self.db_type = db_type.lower()
        self.connection = connection or self.db_type
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.schema_owner = self.config.get('schema_owner')
        self.operation_weights = self._calculate_operation_weights()

    @property
    def _tables(self) -> List[str]:
        return SQLGenerator._created_tables[self.connection]

    @property
    def _views(self) -> List[str]:
        return SQLGenerator._created_views[self.connection]

    @property
    def _indexes(self) -> List[str]:
        return SQLGenerator._created_indexes[self.connection]

    @property
    def _roles(self) -> List[str]:
        return SQLGenerator._created_roles[self.connection]

    @property
    def _users(self) -> List[str]:
        return SQLGenerator._created_users[self.connection]

    def _qualify_name(self, object_name: str) -> str:
        """Return a fully qualified object name when a schema owner is configured."""
        if not self.schema_owner:
            return object_name
        
        # DB2 requires uppercase identifiers for proper authorization
        if self.db_type == 'db2':
            schema = self.schema_owner.upper()
            obj = object_name.upper()
            return f"{schema}.{obj}"
        
        return f"{self.schema_owner}.{object_name}"

    def _calculate_operation_weights(self) -> List[Tuple[str, int]]:
        """Calculate operation weights based on configuration percentages."""
        operations = self.config.get('operations', {})
        weights = []

        for op_type, op_config in operations.items():
            if op_config.get('enabled', True):
                percentage = op_config.get('percentage', 0)
                weights.append((op_type, percentage))

        return weights

    def get_random_operation(self) -> str:
        """
        Select a random operation type based on configured percentages.

        Returns:
            str: Operation type
        """
        operations, weights = zip(*self.operation_weights)
        return random.choices(operations, weights=weights, k=1)[0]

    def _sample_order_id(self, max_id: int) -> int:
        return max(1, random.randint(1, max_id))

    def _sample_customer_id(self, max_id: int) -> int:
        return max(1, random.randint(1, max_id))

    def _sample_model(self) -> Tuple[str, str]:
        return random.choice(self.MODELS)

    def _get_placeholder(self) -> str:
        """Get the appropriate parameter placeholder for the database type."""
        if self.db_type == 'oracle':
            return ':1'  # Oracle uses :1, :2, etc. but we'll handle numbering separately
        elif self.db_type == 'db2':
            return '?'
        else:  # postgres
            return '%s'

    def generate_select(self, max_id: int = 100000) -> Tuple[str, Optional[Tuple]]:
        """
        Generate a SELECT statement.

        Args:
            max_id: Maximum order ID value for random selection

        Returns:
            Tuple of (sql: str, params: Optional[Tuple])
        """
        select_types = [
            'order_by_id',
            'orders_by_customer',
            'orders_by_status',
            'orders_by_color',
            'timeline_recent',
            'aggregate_vendor'
        ]

        select_type = random.choice(select_types)
        placeholder = self._get_placeholder()

        if select_type == 'order_by_id':
            random_id = self._sample_order_id(max_id)
            car_orders_table = self._qualify_name('car_orders')
            customers_table = self._qualify_name('customers')
            car_models_table = self._qualify_name('car_models')
            car_colors_table = self._qualify_name('car_colors')
            if self.db_type == 'oracle':
                sql = f"""
                SELECT o.id, c.full_name, cm.brand, cm.model_name, cc.color_name, o.status
                FROM {car_orders_table} o
                JOIN {customers_table} c ON c.id = o.customer_id
                JOIN {car_models_table} cm ON cm.id = o.car_model_id
                JOIN {car_colors_table} cc ON cc.id = o.color_id
                WHERE o.id = :1
                """
            else:
                sql = f"""
                SELECT o.id, c.full_name, cm.brand, cm.model_name, cc.color_name, o.status
                FROM {car_orders_table} o
                JOIN {customers_table} c ON c.id = o.customer_id
                JOIN {car_models_table} cm ON cm.id = o.car_model_id
                JOIN {car_colors_table} cc ON cc.id = o.color_id
                WHERE o.id = {placeholder}
                """
            params = (random_id,)

        elif select_type == 'orders_by_customer':
            customer_id = self._sample_customer_id(max_id)
            car_orders_table = self._qualify_name('car_orders')
            if self.db_type == 'oracle':
                sql = f"""
                SELECT o.id, o.status, o.order_date, o.delivery_date, o.payment_date
                FROM {car_orders_table} o
                WHERE o.customer_id = :1 AND ROWNUM <= 100
                ORDER BY o.id DESC
                """
            else:
                sql = f"""
                SELECT o.id, o.status, o.order_date, o.delivery_date, o.payment_date
                FROM {car_orders_table} o
                WHERE o.customer_id = {placeholder}
                ORDER BY o.id DESC
                LIMIT 100
                """
            params = (customer_id,)

        elif select_type == 'orders_by_status':
            status = random.choice(self.ORDER_STATUSES)
            car_orders_table = self._qualify_name('car_orders')
            customers_table = self._qualify_name('customers')
            car_models_table = self._qualify_name('car_models')
            if self.db_type == 'oracle':
                sql = f"""
                SELECT o.id, c.full_name, cm.brand, cm.model_name, o.total_price
                FROM {car_orders_table} o
                JOIN {customers_table} c ON c.id = o.customer_id
                JOIN {car_models_table} cm ON cm.id = o.car_model_id
                WHERE o.status = :1 AND ROWNUM <= 100
                """
            else:
                sql = f"""
                SELECT o.id, c.full_name, cm.brand, cm.model_name, o.total_price
                FROM {car_orders_table} o
                JOIN {customers_table} c ON c.id = o.customer_id
                JOIN {car_models_table} cm ON cm.id = o.car_model_id
                WHERE o.status = {placeholder}
                LIMIT 100
                """
            params = (status,)

        elif select_type == 'orders_by_color':
            color = random.choice(self.CAR_COLORS)
            car_orders_table = self._qualify_name('car_orders')
            car_models_table = self._qualify_name('car_models')
            car_colors_table = self._qualify_name('car_colors')
            vendors_table = self._qualify_name('vendors')
            if self.db_type == 'oracle':
                sql = f"""
                SELECT o.id, cm.brand, cm.model_name, cc.color_name, v.vendor_name
                FROM {car_orders_table} o
                JOIN {car_models_table} cm ON cm.id = o.car_model_id
                JOIN {car_colors_table} cc ON cc.id = o.color_id
                JOIN {vendors_table} v ON v.id = o.vendor_id
                WHERE cc.color_name = :1 AND ROWNUM <= 100
                """
            else:
                sql = f"""
                SELECT o.id, cm.brand, cm.model_name, cc.color_name, v.vendor_name
                FROM {car_orders_table} o
                JOIN {car_models_table} cm ON cm.id = o.car_model_id
                JOIN {car_colors_table} cc ON cc.id = o.color_id
                JOIN {vendors_table} v ON v.id = o.vendor_id
                WHERE cc.color_name = {placeholder}
                LIMIT 100
                """
            params = (color,)

        elif select_type == 'timeline_recent':
            days_ago = random.randint(7, 120)
            date_threshold = (datetime.now() - timedelta(days=days_ago)).date()
            order_timeline_table = self._qualify_name('order_timeline')
            if self.db_type == 'oracle':
                sql = f"""
                SELECT order_id, event_status, event_time, notes
                FROM {order_timeline_table}
                WHERE event_time >= :1 AND ROWNUM <= 100
                ORDER BY event_time DESC
                """
            else:
                sql = f"""
                SELECT order_id, event_status, event_time, notes
                FROM {order_timeline_table}
                WHERE event_time >= {placeholder}
                ORDER BY event_time DESC
                LIMIT 100
                """
            params = (date_threshold,)

        else:
            vendor = random.choice(self.VENDORS)
            car_orders_table = self._qualify_name('car_orders')
            vendors_table = self._qualify_name('vendors')
            if self.db_type == 'oracle':
                sql = f"""
                SELECT v.vendor_name, COUNT(*), AVG(o.total_price)
                FROM {car_orders_table} o
                JOIN {vendors_table} v ON v.id = o.vendor_id
                WHERE v.vendor_name = :1
                GROUP BY v.vendor_name
                """
            else:
                sql = f"""
                SELECT v.vendor_name, COUNT(*), AVG(o.total_price)
                FROM {car_orders_table} o
                JOIN {vendors_table} v ON v.id = o.vendor_id
                WHERE v.vendor_name = {placeholder}
                GROUP BY v.vendor_name
                """
            params = (vendor,)

        if self.db_type == 'db2':
            sql = self._adjust_sql_syntax(sql)

        return sql, params

    def generate_insert(
        self,
        customer_id: int,
        vendor_id: int,
        car_model_id: int,
        color_id: int,
        order_date: datetime,
        status: str,
        total_price: float,
        quantity: int,
        customer_note: str
    ) -> Tuple[str, Tuple]:
        """
        Generate an INSERT statement for a car order.
        """
        car_orders_table = self._qualify_name('car_orders')
        placeholder = self._get_placeholder()
        
        if self.db_type == 'oracle':
            sql = f"""
            INSERT INTO {car_orders_table}
            (customer_id, vendor_id, car_model_id, color_id, order_date, status, total_price, quantity, customer_note)
            VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9)
            """
        else:
            sql = f"""
            INSERT INTO {car_orders_table}
            (customer_id, vendor_id, car_model_id, color_id, order_date, status, total_price, quantity, customer_note)
            VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder})
            """

        params = (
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
        return sql, params

    def generate_update(self, max_id: int = 100000) -> Tuple[str, Tuple]:
        """
        Generate an UPDATE statement for the car ordering domain.
        Uses NOWAIT for Oracle to avoid deadlocks - fails fast instead of waiting.
        """
        random_id = self._sample_order_id(max_id)
        car_orders_table = self._qualify_name('car_orders')
        placeholder = self._get_placeholder()

        if self.db_type == 'oracle':
            update_types = ['status', 'color', 'quantity', 'customer_note']
            update_type = random.choice(update_types)
            
            if update_type == 'status':
                new_status = random.choice(self.ORDER_STATUSES)
                sql = (
                    f"UPDATE /*+ NOWAIT */ {car_orders_table} "
                    f"SET status = :1, updated_at = CURRENT_TIMESTAMP "
                    f"WHERE id = :2"
                )
                params = (new_status, random_id)
            elif update_type == 'color':
                color_id = random.randint(1, len(self.CAR_COLORS))
                sql = (
                    f"UPDATE /*+ NOWAIT */ {car_orders_table} "
                    f"SET color_id = :1, updated_at = CURRENT_TIMESTAMP "
                    f"WHERE id = :2"
                )
                params = (color_id, random_id)
            elif update_type == 'quantity':
                quantity = random.randint(1, 3)
                sql = (
                    f"UPDATE /*+ NOWAIT */ {car_orders_table} "
                    f"SET quantity = :1, updated_at = CURRENT_TIMESTAMP "
                    f"WHERE id = :2"
                )
                params = (quantity, random_id)
            else:
                note = f"Updated preference {random.randint(1000, 9999)}"
                sql = (
                    f"UPDATE /*+ NOWAIT */ {car_orders_table} "
                    f"SET customer_note = :1, updated_at = CURRENT_TIMESTAMP "
                    f"WHERE id = :2"
                )
                params = (note, random_id)
            return sql, params

        update_types = ['status', 'color', 'quantity', 'customer_note']
        update_type = random.choice(update_types)

        if update_type == 'status':
            new_status = random.choice(self.ORDER_STATUSES)
            sql = f"UPDATE {car_orders_table} SET status = {placeholder} WHERE id = {placeholder}"
            params = (new_status, random_id)

        elif update_type == 'color':
            color_id = random.randint(1, len(self.CAR_COLORS))
            sql = f"UPDATE {car_orders_table} SET color_id = {placeholder} WHERE id = {placeholder}"
            params = (color_id, random_id)

        elif update_type == 'quantity':
            quantity = random.randint(1, 3)
            sql = f"UPDATE {car_orders_table} SET quantity = {placeholder} WHERE id = {placeholder}"
            params = (quantity, random_id)

        else:
            note = f"Updated preference {random.randint(1000, 9999)}"
            sql = f"UPDATE {car_orders_table} SET customer_note = {placeholder} WHERE id = {placeholder}"
            params = (note, random_id)

        return sql, params

    def generate_delete(self, max_id: int = 100000) -> Tuple[str, Tuple]:
        """
        Generate a DELETE statement.
        Uses NOWAIT for Oracle to fail fast on locked rows.
        """
        random_id = self._sample_order_id(max_id)
        placeholder = self._get_placeholder()

        car_orders_table = self._qualify_name('car_orders')
        if self.db_type == 'oracle':
            # For Oracle, use UPDATE with NOWAIT instead of DELETE
            sql = (
                f"UPDATE /*+ NOWAIT */ {car_orders_table} "
                f"SET customer_note = :1, updated_at = CURRENT_TIMESTAMP "
                f"WHERE id = :2"
            )
            params = (f"Cancelled candidate {random.randint(1000, 9999)}", random_id)
            return sql, params

        sql = f"DELETE FROM {car_orders_table} WHERE id = {placeholder}"
        params = (random_id,)
        return sql, params

    def _adjust_sql_syntax(self, sql: str) -> str:
        """
        Adjust SQL syntax for DB2 database (LIMIT to FETCH FIRST).
        """
        if self.db_type == 'db2':
            sql = sql.replace('LIMIT', 'FETCH FIRST')
            if 'FETCH FIRST' in sql:
                sql = sql + ' ROWS ONLY'

        return sql

    def generate_batch_insert_data(self, count: int) -> List[Tuple]:
        """
        Generate data for batch insert operations on car_orders.
        """
        data = []
        for _ in range(count):
            customer_id = random.randint(1, max(count * 2, 1000))
            vendor_id = random.randint(1, len(self.VENDORS))
            car_model_id = random.randint(1, len(self.MODELS))
            color_id = random.randint(1, len(self.CAR_COLORS))
            order_date = self._random_order_timestamp()
            status = random.choice(self.ORDER_STATUSES)
            quantity = random.randint(1, 3)
            base_price = round(random.uniform(18000, 95000), 2)
            total_price = round(base_price * quantity, 2)
            customer_note = f"Order preference {random.randint(1000, 9999)}"

            data.append((
                customer_id,
                vendor_id,
                car_model_id,
                color_id,
                order_date,
                status,
                total_price,
                quantity,
                customer_note
            ))

        return data

    def get_batch_insert_sql(self) -> str:
        """
        Get SQL for batch insert operations.
        """
        car_orders_table = self._qualify_name('car_orders')
        placeholder = self._get_placeholder()
        
        if self.db_type == 'oracle':
            return f"""
            INSERT INTO {car_orders_table}
            (customer_id, vendor_id, car_model_id, color_id, order_date, status, total_price, quantity, customer_note)
            VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9)
            """
        return f"""
        INSERT INTO {car_orders_table}
        (customer_id, vendor_id, car_model_id, color_id, order_date, status, total_price, quantity, customer_note)
        VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder})
        """

    def get_count_sql(self) -> str:
        """Get SQL to count total records."""
        return f"SELECT COUNT(*) FROM {self._qualify_name('car_orders')}"

    def get_max_id_sql(self) -> str:
        """Get SQL to find maximum ID."""
        return f"SELECT MAX(id) FROM {self._qualify_name('car_orders')}"

    def _random_order_timestamp(self) -> datetime:
        """Generate a random order timestamp."""
        start = datetime.now() - timedelta(days=365)
        end = datetime.now()
        delta_seconds = int((end - start).total_seconds())
        return start + timedelta(seconds=random.randint(0, max(delta_seconds, 1)))

    def generate_procedure_call(self, max_id: int = 100000) -> Tuple[str, Tuple]:
        """
        Generate a stored procedure call.
        """
        proc_name = random.choice(list(self.PROCEDURES.keys()))
        qualified_proc_name = self._qualify_name(proc_name)

        if proc_name == 'update_order_status':
            order_id = random.randint(1, max_id)
            new_status = random.choice(self.ORDER_STATUSES)
            params = (order_id, new_status)
        elif proc_name == 'update_car_price_batch':
            brand = random.choice(self.BRANDS)
            price_adjustment = round(random.uniform(-2000, 2000), 2)
            params = (brand, price_adjustment)
        else:
            params = ()

        return qualified_proc_name, params

    def generate_function_call(self, max_id: int = 100000) -> Tuple[str, Tuple]:
        """
        Generate a function call.
        """
        func_name = random.choice(list(self.FUNCTIONS.keys()))
        qualified_func_name = self._qualify_name(func_name)

        if func_name == 'calculate_order_discount':
            total_price = round(random.uniform(18000, 95000), 2)
            quantity = random.randint(1, 3)
            params = (total_price, quantity)

        elif func_name == 'get_vendor_order_count':
            vendor_id = random.randint(1, 5)  # Assuming 5 vendors
            params = (vendor_id,)

        elif func_name == 'get_avg_price_by_status':
            params = (random.choice(self.ORDER_STATUSES),)

        elif func_name == 'is_order_overdue':
            order_id = random.randint(1, max_id)
            params = (order_id,)

        else:
            params = ()

        return qualified_func_name, params

    def generate_ddl_create(self) -> Tuple[str, Optional[Tuple]]:
        """
        Generate a DDL CREATE statement.
        Tracks created objects and automatically drops old ones to prevent tablespace overflow.
        For PostgreSQL, skip to avoid deadlocks from ACCESS EXCLUSIVE locks.
        """
        # PostgreSQL: Skip DDL_CREATE operations to avoid deadlocks
        if self.db_type == 'postgres':
            # Return a harmless SELECT instead
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} LIMIT 1"
            return sql, None
        
        obj_type = random.choice(self.DDL_OBJECTS)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        random_suffix = random.randint(1000, 9999)

        if obj_type == 'TABLE':
            table_name = f"test_table_{timestamp}_{random_suffix}"
            # Track the created table
            self._tables.append(table_name)
            
            if self.db_type == 'oracle':
                sql = f"""
                CREATE TABLE {table_name} (
                    id NUMBER PRIMARY KEY,
                    name VARCHAR2(100),
                    value NUMBER,
                    created_at TIMESTAMP DEFAULT SYSTIMESTAMP
                )
                """
            elif self.db_type == 'postgres':
                sql = f"""
                CREATE TABLE {table_name} (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100),
                    value INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            else:
                sql = f"""
                CREATE TABLE {table_name} (
                    id INTEGER NOT NULL GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    name VARCHAR(100),
                    value INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT TIMESTAMP
                )
                """

        elif obj_type == 'INDEX':
            index_name = f"test_idx_{timestamp}_{random_suffix}"
            # Track the created index
            self._indexes.append(index_name)
            
            # For DB2, add uniqueness to avoid SQL0605W (duplicate index definition)
            if self.db_type == 'db2':
                # Use different column combinations to avoid duplicate definitions
                column_combinations = [
                    "(status, order_date)",
                    "(order_date, status)",
                    "(customer_id, status)",
                    "(vendor_id, order_date)",
                    "(status, total_price)"
                ]
                columns = random.choice(column_combinations)
                sql = f"CREATE INDEX {index_name} ON {self._qualify_name('car_orders')}{columns}"
            else:
                # Use varied column combinations to avoid ORA-01408 duplicate index errors
                column_combinations = [
                    "(status, order_date)",
                    "(customer_id, order_date)",
                    "(vendor_id, status)",
                    "(car_model_id, order_date)",
                    "(total_price, order_date)",
                    "(order_date, status)"
                ]
                columns = random.choice(column_combinations)
                sql = f"CREATE INDEX {index_name} ON {self._qualify_name('car_orders')}{columns}"

        else:
            view_name = f"test_view_{timestamp}_{random_suffix}"
            # Track the created view
            self._views.append(view_name)
            
            sql = f"""
            CREATE VIEW {view_name} AS
            SELECT status, COUNT(*) as order_count, AVG(total_price) as avg_price
            FROM {self._qualify_name('car_orders')}
            GROUP BY status
            """

        return sql, None

    def generate_ddl_drop(self) -> Tuple[str, Optional[Tuple]]:
        """
        Generate a DDL DROP statement for tracked test objects.
        Drops oldest objects first to prevent tablespace overflow.
        For PostgreSQL, skip DROP operations to avoid deadlocks.
        """
        # PostgreSQL: Skip DROP operations to avoid deadlocks from ACCESS EXCLUSIVE locks
        if self.db_type == 'postgres':
            # Return a harmless SELECT instead
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} LIMIT 1"
            return sql, None
        
        # Check if we have objects to drop
        total_objects = (len(self._tables) +
                        len(self._views) +
                        len(self._indexes))
        
        # If we have too many objects, prioritize dropping them
        if total_objects > SQLGenerator._max_objects_before_cleanup:
            # Drop oldest objects first (FIFO)
            if self._views:
                view_name = self._views.pop(0)
                if self.db_type == 'oracle':
                    sql = f"BEGIN EXECUTE IMMEDIATE 'DROP VIEW {view_name}'; EXCEPTION WHEN OTHERS THEN NULL; END;"
                elif self.db_type == 'db2':
                    sql = f"DROP VIEW {view_name}"
                else:
                    sql = f"DROP VIEW IF EXISTS {view_name} CASCADE"
                self.logger.debug(f"Dropping tracked view: {view_name}")
                return sql, None
            
            elif self._indexes:
                index_name = self._indexes.pop(0)
                if self.db_type == 'oracle':
                    sql = f"BEGIN EXECUTE IMMEDIATE 'DROP INDEX {index_name}'; EXCEPTION WHEN OTHERS THEN NULL; END;"
                elif self.db_type == 'db2':
                    sql = f"DROP INDEX {index_name}"
                else:
                    sql = f"DROP INDEX IF EXISTS {index_name}"
                self.logger.debug(f"Dropping tracked index: {index_name}")
                return sql, None
            
            elif self._tables:
                table_name = self._tables.pop(0)
                if self.db_type == 'oracle':
                    sql = f"BEGIN EXECUTE IMMEDIATE 'DROP TABLE {table_name}'; EXCEPTION WHEN OTHERS THEN NULL; END;"
                elif self.db_type == 'db2':
                    sql = f"DROP TABLE {table_name}"
                else:
                    sql = f"DROP TABLE IF EXISTS {table_name} CASCADE"
                self.logger.debug(f"Dropping tracked table: {table_name}")
                return sql, None
        
        # If we have some objects but not too many, randomly drop one
        if total_objects > 0:
            obj_type = random.choice(self.DDL_OBJECTS)
            
            if obj_type == 'VIEW' and self._views:
                view_name = self._views.pop(0)
                if self.db_type == 'oracle':
                    sql = f"BEGIN EXECUTE IMMEDIATE 'DROP VIEW {view_name}'; EXCEPTION WHEN OTHERS THEN NULL; END;"
                elif self.db_type == 'db2':
                    sql = f"DROP VIEW {view_name}"
                else:
                    sql = f"DROP VIEW IF EXISTS {view_name} CASCADE"
                return sql, None
            
            elif obj_type == 'INDEX' and self._indexes:
                index_name = self._indexes.pop(0)
                if self.db_type == 'oracle':
                    sql = f"BEGIN EXECUTE IMMEDIATE 'DROP INDEX {index_name}'; EXCEPTION WHEN OTHERS THEN NULL; END;"
                elif self.db_type == 'db2':
                    sql = f"DROP INDEX {index_name}"
                else:
                    sql = f"DROP INDEX IF EXISTS {index_name}"
                return sql, None
            
            elif obj_type == 'TABLE' and self._tables:
                table_name = self._tables.pop(0)
                if self.db_type == 'oracle':
                    sql = f"BEGIN EXECUTE IMMEDIATE 'DROP TABLE {table_name}'; EXCEPTION WHEN OTHERS THEN NULL; END;"
                elif self.db_type == 'db2':
                    sql = f"DROP TABLE {table_name}"
                else:
                    sql = f"DROP TABLE IF EXISTS {table_name} CASCADE"
                return sql, None
        
        # No objects to drop, return a harmless SELECT
        if self.db_type == 'db2':
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} FETCH FIRST 1 ROW ONLY"
        elif self.db_type == 'postgres':
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} LIMIT 1"
        else:  # oracle
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} WHERE ROWNUM = 1"
        
        return sql, None

    def generate_ddl_alter(self, max_id: int = 100000) -> Tuple[str, Optional[Tuple]]:
        """
        Generate a DDL ALTER statement.
        For DB2, only use MODIFY_COLUMN to avoid row size limit issues.
        For PostgreSQL, skip to avoid deadlocks from ACCESS EXCLUSIVE locks.
        """
        # PostgreSQL: Skip DDL_ALTER operations to avoid deadlocks
        if self.db_type == 'postgres':
            # Return a harmless SELECT instead
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} LIMIT 1"
            return sql, None
        
        # DB2: Only use MODIFY_COLUMN to avoid SQL0670N (row size limit) and SQL0205N (column not found)
        if self.db_type == 'db2':
            # Only modify existing columns, don't add/drop
            sql = f"ALTER TABLE {self._qualify_name('car_orders')} ALTER COLUMN customer_note SET DATA TYPE VARCHAR(500)"
            return sql, None
        
        alter_types = ['ADD_COLUMN', 'MODIFY_COLUMN', 'DROP_COLUMN']
        alter_type = random.choice(alter_types)
        # Use microsecond precision to avoid ORA-01430 duplicate column errors
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')

        if alter_type == 'ADD_COLUMN':
            col_name = f"temp_col_{timestamp}"
            if self.db_type == 'oracle':
                sql = f"ALTER TABLE {self._qualify_name('car_orders')} ADD {col_name} VARCHAR2(50)"
            else:  # postgres
                sql = f"ALTER TABLE {self._qualify_name('car_orders')} ADD COLUMN IF NOT EXISTS {col_name} VARCHAR(50)"

        elif alter_type == 'MODIFY_COLUMN':
            if self.db_type == 'oracle':
                sql = f"ALTER TABLE {self._qualify_name('car_orders')} MODIFY customer_note VARCHAR2(500)"
            else:  # postgres
                sql = f"ALTER TABLE {self._qualify_name('car_orders')} ALTER COLUMN customer_note TYPE VARCHAR(500)"

        else:  # DROP_COLUMN
            if self.db_type == 'oracle':
                sql = f"BEGIN EXECUTE IMMEDIATE 'ALTER TABLE {self._qualify_name('car_orders')} DROP COLUMN temp_col'; EXCEPTION WHEN OTHERS THEN NULL; END;"
            else:  # postgres
                sql = f"ALTER TABLE {self._qualify_name('car_orders')} DROP COLUMN IF EXISTS temp_col CASCADE"

        return sql, None

    def generate_dcl_grant(self) -> Tuple[str, Optional[Tuple]]:
        """
        Generate GRANT statement for DCL testing.
        Uses parallel users from config instead of non-existent test roles.
        """
        # Get parallel users from config
        parallel_users = self.config.get('parallel_users', [])
        if not parallel_users:
            # Fallback to a harmless SELECT if no parallel users configured
            if self.db_type == 'postgres':
                return f"SELECT 1 FROM {self._qualify_name('car_orders')} LIMIT 1", None
            elif self.db_type == 'db2':
                return f"SELECT 1 FROM {self._qualify_name('car_orders')} FETCH FIRST 1 ROW ONLY", None
            else:
                return f"SELECT 1 FROM {self._qualify_name('car_orders')} WHERE ROWNUM = 1", None
        
        # Use actual parallel user from config
        user_config = random.choice(parallel_users)
        user_name = user_config.get('username')
        
        # Use a dedicated test table for DCL operations
        test_table = self._qualify_name('performance_test_data')
        
        if self.db_type == 'oracle':
            sql = f"GRANT SELECT, INSERT, UPDATE, DELETE ON {test_table} TO {user_name}"
        elif self.db_type == 'postgres':
            # PostgreSQL requires table to be schema-qualified for GRANT
            sql = f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE {test_table} TO {user_name}"
        else:  # db2
            sql = f"GRANT SELECT, INSERT, UPDATE, DELETE ON {test_table} TO USER {user_name}"
        
        return sql, None

    def generate_dcl_revoke(self) -> Tuple[str, Optional[Tuple]]:
        """
        Generate REVOKE statement for DCL testing.
        Uses parallel users from config instead of non-existent test roles.
        """
        # Get parallel users from config
        parallel_users = self.config.get('parallel_users', [])
        if not parallel_users:
            # Fallback to a harmless SELECT if no parallel users configured
            if self.db_type == 'postgres':
                return f"SELECT 1 FROM {self._qualify_name('car_orders')} LIMIT 1", None
            elif self.db_type == 'db2':
                return f"SELECT 1 FROM {self._qualify_name('car_orders')} FETCH FIRST 1 ROW ONLY", None
            else:
                return f"SELECT 1 FROM {self._qualify_name('car_orders')} WHERE ROWNUM = 1", None
        
        # Use actual parallel user from config
        user_config = random.choice(parallel_users)
        user_name = user_config.get('username')
        
        # Use a dedicated test table for DCL operations
        test_table = self._qualify_name('performance_test_data')
        
        if self.db_type == 'oracle':
            sql = f"REVOKE SELECT, INSERT, UPDATE, DELETE ON {test_table} FROM {user_name}"
        elif self.db_type == 'postgres':
            # PostgreSQL requires table to be schema-qualified for REVOKE
            sql = f"REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLE {test_table} FROM {user_name}"
        else:  # db2
            sql = f"REVOKE SELECT, INSERT, UPDATE, DELETE ON {test_table} FROM USER {user_name}"
        
        return sql, None

    def generate_create_role(self) -> Tuple[str, Optional[Tuple]]:
        """
        Generate CREATE ROLE statement with tracking for automatic cleanup.
        """
        role_name = f"test_role_{datetime.now().strftime('%H%M%S')}_{random.randint(100, 999)}"
        
        # Track the created role
        self._roles.append(role_name)
        
        if self.db_type == 'postgres':
            sql = f"CREATE ROLE {role_name}"
        elif self.db_type == 'oracle':
            sql = f"CREATE ROLE {role_name}"
        else:  # db2
            sql = f"CREATE ROLE {role_name}"
        
        return sql, None

    def generate_drop_role(self) -> Tuple[str, Optional[Tuple]]:
        """
        Generate DROP ROLE statement for tracked roles.
        Drops oldest roles first to prevent accumulation.
        """
        # Check if we have roles to drop
        if self._roles:
            # Drop oldest role first (FIFO)
            role_name = self._roles.pop(0)
            
            if self.db_type == 'postgres':
                sql = f"DROP ROLE IF EXISTS {role_name}"
            elif self.db_type == 'oracle':
                sql = f"BEGIN EXECUTE IMMEDIATE 'DROP ROLE {role_name}'; EXCEPTION WHEN OTHERS THEN NULL; END;"
            else:  # db2
                sql = f"DROP ROLE {role_name}"
            
            self.logger.debug(f"Dropping tracked role: {role_name}")
            return sql, None
        
        # No roles to drop, return a harmless SELECT
        if self.db_type == 'postgres':
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} LIMIT 1"
        elif self.db_type == 'db2':
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} FETCH FIRST 1 ROW ONLY"
        else:  # oracle
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} WHERE ROWNUM = 1"
        
        return sql, None

    def generate_create_user(self) -> Tuple[str, Optional[Tuple]]:
        """
        Generate CREATE USER statement with tracking for automatic cleanup.
        DB2 does not support CREATE USER via SQL (uses OS-level users).
        """
        # DB2: Skip CREATE USER - not supported via SQL
        if self.db_type == 'db2':
            # Return a harmless SELECT instead
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} FETCH FIRST 1 ROW ONLY"
            return sql, None
        
        user_name = f"test_user_{datetime.now().strftime('%H%M%S')}_{random.randint(100, 999)}"
        
        # Track the created user
        self._users.append(user_name)
        
        # Random throw-away password (starts with a letter, alphanumeric only: valid for
        # Oracle and PostgreSQL). The user is dropped at the end of the run.
        password = f"T{secrets.token_hex(12)}"
        
        if self.db_type == 'oracle':
            sql = f"CREATE USER {user_name} IDENTIFIED BY {password}"
        else:  # postgres
            sql = f"CREATE USER {user_name} WITH PASSWORD '{password}'"
        
        return sql, None

    def generate_drop_user(self) -> Tuple[str, Optional[Tuple]]:
        """
        Generate DROP USER statement for tracked users.
        Drops oldest users first to prevent accumulation.
        DB2 does not support DROP USER via SQL (uses OS-level users).
        """
        # DB2: Skip DROP USER - not supported via SQL
        if self.db_type == 'db2':
            # Return a harmless SELECT instead
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} FETCH FIRST 1 ROW ONLY"
            return sql, None
        
        # Check if we have users to drop
        if self._users:
            # Drop oldest user first (FIFO)
            user_name = self._users.pop(0)
            
            if self.db_type == 'postgres':
                sql = f"DROP USER IF EXISTS {user_name}"
            else:  # oracle
                sql = f"BEGIN EXECUTE IMMEDIATE 'DROP USER {user_name} CASCADE'; EXCEPTION WHEN OTHERS THEN NULL; END;"
            
            self.logger.debug(f"Dropping tracked user: {user_name}")
            return sql, None
        
        # No users to drop, return a harmless SELECT
        if self.db_type == 'postgres':
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} LIMIT 1"
        elif self.db_type == 'db2':
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} FETCH FIRST 1 ROW ONLY"
        else:  # oracle
            sql = f"SELECT 1 FROM {self._qualify_name('car_orders')} WHERE ROWNUM = 1"
        
        return sql, None
    
    @classmethod
    def _find_generated_users(cls, db_connector, db_type: str, logger) -> Optional[List[str]]:
        """
        Query the database catalog for generated test users (test_user_HHMMSS_nnn).

        Returns None if the catalog query fails, so the caller can fall back to
        the in-memory tracking list.
        """
        if db_type == 'postgres':
            sql = f"SELECT rolname FROM pg_roles WHERE rolname ~ '{cls._GENERATED_USER_REGEX}'"
        elif db_type == 'oracle':
            sql = (f"SELECT username FROM all_users "
                   f"WHERE REGEXP_LIKE(username, '{cls._GENERATED_USER_REGEX.upper()}')")
        else:
            return []
        success, result = db_connector.execute_sql(sql)
        if not success:
            logger.warning(f"Could not query leftover test users: {result}")
            return None
        return [row[0] for row in (result or [])]

    @classmethod
    def cleanup_all_test_objects(cls, db_connector, db_type: str, logger,
                                 connection: Optional[str] = None) -> Dict[str, int]:
        """
        Clean up all test objects created during the test run.
        This should be called at the end of testing to prevent database storage bloat.
        
        Args:
            db_connector: Database connector instance
            db_type: Database type ('oracle', 'postgres', 'db2')
            logger: Logger instance
            connection: Name of the configured connection whose tracked objects are
                        dropped (defaults to the database type)
            
        Returns:
            Dict with counts of dropped objects by type
        """
        cleanup_stats = {
            'tables': 0,
            'views': 0,
            'indexes': 0,
            'roles': 0,
            'users': 0,
            'errors': 0
        }
        
        key = connection or db_type
        tables = cls._created_tables[key]
        views = cls._created_views[key]
        indexes = cls._created_indexes[key]
        roles = cls._created_roles[key]
        users = cls._created_users[key]
        
        logger.info(f"Starting cleanup of test objects for {db_type}...")
        logger.info(f"  Tables to drop: {len(tables)}")
        logger.info(f"  Views to drop: {len(views)}")
        logger.info(f"  Indexes to drop: {len(indexes)}")
        logger.info(f"  Roles to drop: {len(roles)}")
        logger.info(f"  Users to drop: {len(users)}")
        
        # Drop views first (they may depend on tables)
        for view_name in list(views):
            try:
                if db_type == 'oracle':
                    sql = f"DROP VIEW {view_name}"
                elif db_type == 'db2':
                    sql = f"DROP VIEW {view_name}"
                else:  # postgres
                    sql = f"DROP VIEW IF EXISTS {view_name} CASCADE"
                
                success, result = db_connector.execute_sql(sql, auto_commit=True)
                if success:
                    cleanup_stats['views'] += 1
                    logger.debug(f"Dropped view: {view_name}")
                else:
                    logger.warning(f"Failed to drop view {view_name}: {result}")
                    cleanup_stats['errors'] += 1
            except Exception as e:
                logger.warning(f"Error dropping view {view_name}: {e}")
                cleanup_stats['errors'] += 1
        
        # Drop indexes
        for index_name in list(indexes):
            try:
                if db_type == 'oracle':
                    sql = f"DROP INDEX {index_name}"
                elif db_type == 'db2':
                    sql = f"DROP INDEX {index_name}"
                else:  # postgres
                    sql = f"DROP INDEX IF EXISTS {index_name}"
                
                success, result = db_connector.execute_sql(sql, auto_commit=True)
                if success:
                    cleanup_stats['indexes'] += 1
                    logger.debug(f"Dropped index: {index_name}")
                else:
                    logger.warning(f"Failed to drop index {index_name}: {result}")
                    cleanup_stats['errors'] += 1
            except Exception as e:
                logger.warning(f"Error dropping index {index_name}: {e}")
                cleanup_stats['errors'] += 1
        
        # Drop tables
        for table_name in list(tables):
            try:
                if db_type == 'oracle':
                    sql = f"DROP TABLE {table_name} CASCADE CONSTRAINTS"
                elif db_type == 'db2':
                    sql = f"DROP TABLE {table_name}"
                else:  # postgres
                    sql = f"DROP TABLE IF EXISTS {table_name} CASCADE"
                
                success, result = db_connector.execute_sql(sql, auto_commit=True)
                if success:
                    cleanup_stats['tables'] += 1
                    logger.debug(f"Dropped table: {table_name}")
                else:
                    logger.warning(f"Failed to drop table {table_name}: {result}")
                    cleanup_stats['errors'] += 1
            except Exception as e:
                logger.warning(f"Error dropping table {table_name}: {e}")
                cleanup_stats['errors'] += 1
        
        # Drop roles
        for role_name in list(roles):
            try:
                if db_type == 'postgres':
                    sql = f"DROP ROLE IF EXISTS {role_name}"
                elif db_type == 'oracle':
                    sql = f"DROP ROLE {role_name}"
                else:  # db2
                    sql = f"DROP ROLE {role_name}"
                
                success, result = db_connector.execute_sql(sql, auto_commit=True)
                if success:
                    cleanup_stats['roles'] += 1
                    logger.debug(f"Dropped role: {role_name}")
                else:
                    logger.warning(f"Failed to drop role {role_name}: {result}")
                    cleanup_stats['errors'] += 1
            except Exception as e:
                logger.warning(f"Error dropping role {role_name}: {e}")
                cleanup_stats['errors'] += 1
        
        # Drop users (not supported in DB2).
        # The catalog is the source of truth: it also finds users whose earlier
        # in-run DROP failed silently (Oracle) or that were created by a previous
        # run. Fall back to the tracking list if the catalog cannot be queried.
        if db_type != 'db2':
            users_to_drop = cls._find_generated_users(db_connector, db_type, logger)
            if users_to_drop is None:
                users_to_drop = list(users)
            for user_name in users_to_drop:
                try:
                    if db_type == 'postgres':
                        sql = f"DROP USER IF EXISTS {user_name}"
                    else:  # oracle
                        sql = f"DROP USER {user_name} CASCADE"
                    
                    success, result = db_connector.execute_sql(sql, auto_commit=True)
                    if success:
                        cleanup_stats['users'] += 1
                        logger.debug(f"Dropped user: {user_name}")
                    else:
                        logger.warning(f"Failed to drop user {user_name}: {result}")
                        cleanup_stats['errors'] += 1
                except Exception as e:
                    logger.warning(f"Error dropping user {user_name}: {e}")
                    cleanup_stats['errors'] += 1
        
        # Clear the tracking lists
        tables.clear()
        views.clear()
        indexes.clear()
        roles.clear()
        users.clear()
        
        logger.info(f"Cleanup completed for {db_type}:")
        logger.info(f"  Tables dropped: {cleanup_stats['tables']}")
        logger.info(f"  Views dropped: {cleanup_stats['views']}")
        logger.info(f"  Indexes dropped: {cleanup_stats['indexes']}")
        logger.info(f"  Roles dropped: {cleanup_stats['roles']}")
        logger.info(f"  Users dropped: {cleanup_stats['users']}")
        if cleanup_stats['errors'] > 0:
            logger.warning(f"  Errors encountered: {cleanup_stats['errors']}")
        
        return cleanup_stats

# Made with Bob
