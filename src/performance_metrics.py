"""
Performance Metrics Collector
Collects and manages performance metrics for database operations.
"""

import time
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from collections import defaultdict
from threading import Lock


class PerformanceMetrics:
    """Collects and manages performance metrics for database operations."""
    
    def __init__(self):
        """Initialize performance metrics collector."""
        self.logger = logging.getLogger(__name__)
        self.metrics = []
        self.summary_stats = defaultdict(lambda: {
            'count': 0,
            'total_time': 0.0,
            'min_time': float('inf'),
            'max_time': 0.0,
            'success_count': 0,
            'failure_count': 0
        })
        self.test_start_time = None
        self.test_end_time = None
        self._lock = Lock()
    
    def start_test(self):
        """Mark the start of the performance test."""
        self.test_start_time = datetime.now()
        self.logger.info(f"Performance test started at {self.test_start_time}")
    
    def end_test(self):
        """Mark the end of the performance test."""
        self.test_end_time = datetime.now()
        self.logger.info(f"Performance test ended at {self.test_end_time}")
    
    def record_operation(self, db_type: str, operation: str, duration: float,
                        success: bool, error_message: Optional[str] = None,
                        worker_id: Optional[int] = None,
                        worker_label: Optional[str] = None,
                        connection: Optional[str] = None):
        """
        Record a single operation's metrics.
        
        Args:
            db_type: Database type ('oracle', 'postgres', 'db2')
            operation: Operation type ('select', 'insert', 'update', 'delete')
            duration: Operation duration in seconds
            success: Whether the operation succeeded
            error_message: Optional error message if operation failed
            worker_id: Optional parallel worker identifier
            worker_label: Optional parallel worker or username label
            connection: Name of the configured connection (defaults to db_type)
        """
        connection = connection or db_type
        metric = {
            'timestamp': datetime.now().isoformat(),
            'connection': connection,
            'db_type': db_type,
            'operation': operation,
            'duration_ms': round(duration * 1000, 2),  # Convert to milliseconds
            'success': success,
            'error_message': error_message,
            'worker_id': worker_id,
            'worker_label': worker_label
        }

        with self._lock:
            self.metrics.append(metric)

            # Update summary statistics
            key = (connection, operation)
            stats = self.summary_stats[key]
            stats['count'] += 1

            if success:
                stats['success_count'] += 1
                stats['total_time'] += duration
                stats['min_time'] = min(stats['min_time'], duration)
                stats['max_time'] = max(stats['max_time'], duration)
            else:
                stats['failure_count'] += 1
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get summary statistics for all operations.
        
        Returns:
            Dict containing summary statistics
        """
        summary = {
            'test_start_time': self.test_start_time.isoformat() if self.test_start_time else None,
            'test_end_time': self.test_end_time.isoformat() if self.test_end_time else None,
            'total_duration_seconds': None,
            'total_operations': len(self.metrics),
            'operations_by_type': {},
            'operations_by_database': {}
        }
        
        # Calculate total test duration
        if self.test_start_time and self.test_end_time:
            duration = (self.test_end_time - self.test_start_time).total_seconds()
            summary['total_duration_seconds'] = round(duration, 2)
            summary['operations_per_second'] = round(len(self.metrics) / duration, 2) if duration > 0 else 0
        
        # Aggregate by operation type and database
        for key, stats in self.summary_stats.items():
            db_type, operation = key  # db_type holds the connection name
            
            if stats['success_count'] > 0:
                avg_time = stats['total_time'] / stats['success_count']
                avg_time_ms = round(avg_time * 1000, 2)
                min_time_ms = round(stats['min_time'] * 1000, 2)
                max_time_ms = round(stats['max_time'] * 1000, 2)
            else:
                avg_time_ms = 0
                min_time_ms = 0
                max_time_ms = 0
            
            operation_stats = {
                'total_count': stats['count'],
                'success_count': stats['success_count'],
                'failure_count': stats['failure_count'],
                'success_rate': round(stats['success_count'] / stats['count'] * 100, 2) if stats['count'] > 0 else 0,
                'avg_duration_ms': avg_time_ms,
                'min_duration_ms': min_time_ms,
                'max_duration_ms': max_time_ms
            }
            
            # Add to operations by type
            if operation not in summary['operations_by_type']:
                summary['operations_by_type'][operation] = {}
            summary['operations_by_type'][operation][db_type] = operation_stats
            
            # Add to operations by database
            if db_type not in summary['operations_by_database']:
                summary['operations_by_database'][db_type] = {}
            summary['operations_by_database'][db_type][operation] = operation_stats
        
        return summary
    
    def get_all_metrics(self) -> List[Dict[str, Any]]:
        """
        Get all recorded metrics.
        
        Returns:
            List of all metric records
        """
        return self.metrics
    
    def print_summary(self):
        """Print a formatted summary to console."""
        summary = self.get_summary()
        
        print("\n" + "="*80)
        print("PERFORMANCE TEST SUMMARY")
        print("="*80)
        
        if summary['test_start_time']:
            print(f"Start Time: {summary['test_start_time']}")
        if summary['test_end_time']:
            print(f"End Time: {summary['test_end_time']}")
        if summary['total_duration_seconds']:
            print(f"Total Duration: {summary['total_duration_seconds']} seconds")
            print(f"Operations/Second: {summary.get('operations_per_second', 0)}")
        
        print(f"\nTotal Operations: {summary['total_operations']}")
        
        print("\n" + "-"*80)
        print("RESULTS BY DATABASE")
        print("-"*80)
        
        for db_type, operations in summary['operations_by_database'].items():
            print(f"\n{db_type.upper()}:")
            print(f"  {'Operation':<15} {'Count':<8} {'Success':<8} {'Fail':<8} {'Avg(ms)':<10} {'Min(ms)':<10} {'Max(ms)':<10}")
            print(f"  {'-'*15} {'-'*8} {'-'*8} {'-'*8} {'-'*10} {'-'*10} {'-'*10}")
            
            for operation, stats in operations.items():
                print(f"  {operation:<15} {stats['total_count']:<8} {stats['success_count']:<8} "
                      f"{stats['failure_count']:<8} {stats['avg_duration_ms']:<10.2f} "
                      f"{stats['min_duration_ms']:<10.2f} {stats['max_duration_ms']:<10.2f}")
        
        print("\n" + "-"*80)
        print("RESULTS BY OPERATION TYPE")
        print("-"*80)
        
        for operation, databases in summary['operations_by_type'].items():
            print(f"\n{operation.upper()}:")
            print(f"  {'Database':<15} {'Count':<8} {'Success':<8} {'Fail':<8} {'Avg(ms)':<10} {'Min(ms)':<10} {'Max(ms)':<10}")
            print(f"  {'-'*15} {'-'*8} {'-'*8} {'-'*8} {'-'*10} {'-'*10} {'-'*10}")
            
            for db_type, stats in databases.items():
                print(f"  {db_type:<15} {stats['total_count']:<8} {stats['success_count']:<8} "
                      f"{stats['failure_count']:<8} {stats['avg_duration_ms']:<10.2f} "
                      f"{stats['min_duration_ms']:<10.2f} {stats['max_duration_ms']:<10.2f}")
        
        print("\n" + "="*80)
    
    def clear(self):
        """Clear all collected metrics."""
        self.metrics.clear()
        self.summary_stats.clear()
        self.test_start_time = None
        self.test_end_time = None
        self.logger.info("Metrics cleared")


class Timer:
    """Context manager for timing operations."""
    
    def __init__(self):
        """Initialize timer."""
        self.start_time = None
        self.end_time = None
        self.duration = None
    
    def __enter__(self):
        """Start timing."""
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """End timing."""
        self.end_time = time.time()
        if self.start_time is None:
            self.duration = 0.0
        else:
            self.duration = self.end_time - self.start_time
    
    def get_duration(self) -> float:
        """
        Get the duration in seconds.
        
        Returns:
            float: Duration in seconds
        """
        return self.duration if self.duration is not None else 0.0

# Made with Bob
