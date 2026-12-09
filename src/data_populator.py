"""
Data Populator
Populates databases with initial test data.
"""

import logging
import random
from typing import Callable, Dict, Any, List, Optional, Tuple
from faker import Faker

from .db_connector import DatabaseConnector
from .sql_generator import SQLGenerator


class DataPopulator:
    """Populates databases with test data."""

    def __init__(self, db_connector: DatabaseConnector, config: Dict[str, Any],
                 should_stop: Optional[Callable[[], bool]] = None):
        """
        Initialize data populator.

        Args:
            db_connector: Database connector instance
            config: Test configuration dictionary
            should_stop: Optional callable; when it returns True the seeding ends early (returns False)
        """
        self.db_connector = db_connector
        self.config = config
        self.should_stop = should_stop or (lambda: False)
        self.logger = logging.getLogger(__name__)
        self.fake = Faker()
        self.sql_generator = SQLGenerator(db_connector.db_type, config)
        self.schema_owner = config.get('schema_owner')

    def _placeholders(self, count: int) -> str:
        if self.db_connector.db_type == 'oracle':
            return ', '.join(f':{index}' for index in range(1, count + 1))
        if self.db_connector.db_type == 'db2':
            return ', '.join('?' for _ in range(count))
        return ', '.join('%s' for _ in range(count))

    def _qualified_table(self, table_name: str) -> str:
        if not self.schema_owner:
            return table_name
        return f"{self.schema_owner}.{table_name}"

    def _bulk_insert(self, table_name: str, columns: List[str], rows: List[Tuple]) -> bool:
        if not rows:
            return True

        sql = (
            f"INSERT INTO {self._qualified_table(table_name)} ({', '.join(columns)}) "
            f"VALUES ({self._placeholders(len(columns))})"
        )
        
        # Batch size comes from test_parameters.batch_size (default 1000).
        # For DB2, cap it at 500 to avoid transaction log full errors (SQL0964).
        batch_size = max(1, int(self.config.get('batch_size', 1000)))
        if self.db_connector.db_type == 'db2':
            batch_size = min(batch_size, 500)
        
        for i in range(0, len(rows), batch_size):
            batch = rows[i:i + batch_size]
            success, error = self.db_connector.execute_many(sql, batch)
            if not success:
                self.logger.error(f"Bulk insert failed for {table_name} (batch {i//batch_size + 1}): {error}")
                return False
            
            # Commit after each batch for DB2 to free up transaction log space
            if self.db_connector.db_type == 'db2':
                self.db_connector.commit()
        
        return True

    def _seed_reference_data(self):
        # Check if reference data already exists
        vendor_count_sql = f"SELECT COUNT(*) FROM {self._qualified_table('vendors')}"
        success, result = self.db_connector.execute_sql(vendor_count_sql)
        if success and result and result[0][0] > 0:
            self.logger.info("Reference data already exists. Skipping reference data seeding.")
            return

        vendor_rows = [(vendor_name,) for vendor_name in self.sql_generator.VENDORS]
        color_rows = [(color_name,) for color_name in self.sql_generator.CAR_COLORS]
        model_rows = []
        for brand, model_name in self.sql_generator.MODELS:
            model_rows.append((
                brand,
                model_name,
                random.randint(2021, 2026),
                round(random.uniform(18000, 95000), 2)
            ))

        if not self._bulk_insert('vendors', ['vendor_name'], vendor_rows):
            raise RuntimeError("Failed to seed vendors")
        if not self._bulk_insert('car_colors', ['color_name'], color_rows):
            raise RuntimeError("Failed to seed car colors")
        if not self._bulk_insert('car_models', ['brand', 'model_name', 'model_year', 'base_price'], model_rows):
            raise RuntimeError("Failed to seed car models")

    def _seed_customers(self, customer_count: int) -> bool:
        chunk_size = 5000
        for chunk_start in range(0, customer_count, chunk_size):
            if self.should_stop():
                self.logger.warning("Stop requested: seeding of customers ended early")
                return False
            chunk_end = min(chunk_start + chunk_size, customer_count)
            customer_rows = []
            for i in range(chunk_start, chunk_end):
                first = self.fake.first_name()
                last = self.fake.last_name()
                customer_rows.append((
                    f"{first} {last}",
                    f"{first.lower()}.{last.lower()}_{i}_{random.randint(100, 999)}@example.com",
                    self.fake.phone_number()[:40],
                    self.fake.street_address(),
                    self.fake.city(),
                    self.fake.country()
                ))

            if not self._bulk_insert(
                'customers',
                ['full_name', 'email', 'phone_number', 'street_address', 'city', 'country'],
                customer_rows
            ):
                return False
            if self.db_connector.db_type == 'db2':
                self.db_connector.commit()
            if customer_count > 5000:
                self.logger.info(f"Seeded {chunk_end}/{customer_count} customers...")
        return True

    def get_customer_count(self) -> int:
        """Get the actual number of customers in the database."""
        sql = f"SELECT COUNT(*) FROM {self._qualified_table('customers')}"
        success, result = self.db_connector.execute_sql(sql, ())
        if success and result and result[0]:
            return result[0][0]
        return 0

    def _fetch_scalar_rows(self, sql: str) -> List[int]:
        success, result = self.db_connector.execute_sql(sql)
        if not success or not result:
            return []
        return [row[0] for row in result if row and row[0] is not None]

    def _seed_orders(self, num_records: int) -> bool:
        customer_ids = self._fetch_scalar_rows(f"SELECT id FROM {self._qualified_table('customers')}")
        vendor_ids = self._fetch_scalar_rows(f"SELECT id FROM {self._qualified_table('vendors')}")
        model_ids = self._fetch_scalar_rows(f"SELECT id FROM {self._qualified_table('car_models')}")
        color_ids = self._fetch_scalar_rows(f"SELECT id FROM {self._qualified_table('car_colors')}")

        if not customer_ids or not vendor_ids or not model_ids or not color_ids:
            self.logger.error("Reference data missing for order generation")
            return False

        chunk_size = 5000
        for chunk_start in range(0, num_records, chunk_size):
            if self.should_stop():
                self.logger.warning("Stop requested: seeding of orders ended early")
                return False
            chunk_records = min(chunk_size, num_records - chunk_start)
            
            # Get max order ID
            max_id_sql = f"SELECT COALESCE(MAX(id), 0) FROM {self._qualified_table('car_orders')}"
            success, result = self.db_connector.execute_sql(max_id_sql)
            if not success or not result:
                self.logger.error("Failed to get max order ID")
                return False
            starting_order_id = result[0][0] if result and result[0] else 0

            order_data = []
            for _ in range(chunk_records):
                customer_id = random.choice(customer_ids)
                vendor_id = random.choice(vendor_ids)
                car_model_id = random.choice(model_ids)
                color_id = random.choice(color_ids)
                order_date = self.sql_generator._random_order_timestamp()
                status = random.choice(self.sql_generator.ORDER_STATUSES)
                quantity = random.randint(1, 3)
                total_price = round(random.uniform(18000, 95000) * quantity, 2)
                note = f"Initial order note {random.randint(1000, 9999)}"

                order_data.append({
                    'row': (customer_id, vendor_id, car_model_id, color_id, order_date, status, total_price, quantity, note),
                    'status': status,
                    'order_date': order_date
                })

            order_rows = [d['row'] for d in order_data]
            if not self._bulk_insert(
                'car_orders',
                [
                    'customer_id', 'vendor_id', 'car_model_id', 'color_id',
                    'order_date', 'status', 'total_price', 'quantity', 'customer_note'
                ],
                order_rows
            ):
                return False
            
            if self.db_connector.db_type == 'db2':
                self.db_connector.commit()

            if self.db_connector.db_type == 'db2':
                order_ids_sql = (
                    f"SELECT id FROM {self._qualified_table('car_orders')} "
                    f"WHERE id > {starting_order_id} ORDER BY id "
                    f"FETCH FIRST {len(order_data)} ROWS ONLY"
                )
            elif self.db_connector.db_type == 'oracle':
                order_ids_sql = (
                    f"SELECT id FROM {self._qualified_table('car_orders')} "
                    f"WHERE id > {starting_order_id} AND ROWNUM <= {len(order_data)} ORDER BY id"
                )
            else:
                order_ids_sql = (
                    f"SELECT id FROM {self._qualified_table('car_orders')} "
                    f"WHERE id > {starting_order_id} ORDER BY id "
                    f"LIMIT {len(order_data)}"
                )

            success, result = self.db_connector.execute_sql(order_ids_sql)
            if not success or not result:
                self.logger.error("Failed to fetch newly inserted order IDs")
                return False
            
            inserted_order_ids = [row[0] for row in result]
            if len(inserted_order_ids) != len(order_data):
                self.logger.error(f"Mismatch: inserted {len(order_data)} orders but fetched {len(inserted_order_ids)} IDs")
                return False

            timeline_rows = []
            for order_id, data in zip(inserted_order_ids, order_data):
                status = data['status']
                order_date = data['order_date']
                timeline_rows.append((order_id, 'ORDERED', order_date, 'Order created'))
                if status in ('DELIVERED', 'PAID'):
                    timeline_rows.append((order_id, 'DELIVERED', order_date, 'Vehicle delivered'))
                if status == 'PAID':
                    timeline_rows.append((order_id, 'PAID', order_date, 'Invoice paid'))

            if not self._bulk_insert(
                'order_timeline',
                ['order_id', 'event_status', 'event_time', 'notes'],
                timeline_rows
            ):
                return False
            
            if self.db_connector.db_type == 'db2':
                self.db_connector.commit()
            
            if num_records > 5000:
                self.logger.info(f"Seeded {chunk_start + chunk_records}/{num_records} orders...")
        
        return True

    def populate(self, num_records: int) -> bool:
        """
        Populate database with test data.

        Args:
            num_records: Number of order records to insert

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.logger.info(f"Starting domain data population for {num_records} car orders")

            customer_count = max(num_records * 2, 100)

            self._seed_reference_data()
            if not self._seed_customers(customer_count):
                return False
            if not self._seed_orders(num_records):
                return False

            self.db_connector.commit()
            self.logger.info("Successfully populated database with car ordering domain data")
            return True

        except Exception as e:
            self.logger.error(f"Data population failed: {str(e)}")
            self.db_connector.rollback()
            return False

    def get_record_count(self) -> int:
        """
        Get current record count in the orders table.
        """
        try:
            count_sql = self.sql_generator.get_count_sql()
            success, result = self.db_connector.execute_sql(count_sql)

            if success and result:
                return result[0][0]
            return 0
        except Exception as e:
            self.logger.error(f"Failed to get record count: {str(e)}")
            return 0

    def get_max_id(self) -> int:
        """
        Get maximum ID value in the orders table.
        """
        try:
            max_id_sql = self.sql_generator.get_max_id_sql()
            success, result = self.db_connector.execute_sql(max_id_sql)

            if success and result and result[0][0] is not None:
                return result[0][0]
            return 0
        except Exception as e:
            self.logger.error(f"Failed to get max ID: {str(e)}")
            return 0

# Made with Bob
