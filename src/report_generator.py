"""
Report Generator
Generates performance test reports in various formats.
"""

import glob
import json
import csv
import logging
from typing import Dict, Any, List
from datetime import datetime
import os
import time


class ReportGenerator:
    """Generates performance test reports."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize report generator.
        
        Args:
            config: Output configuration dictionary
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.results_dir = config.get('results_dir', 'results')
        self.timestamp_format = config.get('timestamp_format', '%Y%m%d_%H%M%S')
        # Result files older than this many days are deleted (0 disables the deletion)
        self.retention_days = config.get('retention_days', 10)
        
        # Create results directory if it doesn't exist
        os.makedirs(self.results_dir, exist_ok=True)
    
    # File name patterns of the reports written by this class. Only these are ever deleted.
    RESULT_FILE_PATTERNS = (
        'performance_test_*.json',
        'performance_test_*.csv',
        'performance_summary_*.txt',
    )

    def cleanup_old_results(self) -> int:
        """
        Delete result files older than `retention_days` (by modification time).

        Only regular files that match the report file name patterns inside the
        results directory are considered, so other files are never touched.

        Returns:
            int: Number of deleted files
        """
        try:
            retention_days = float(self.retention_days)
        except (TypeError, ValueError):
            self.logger.warning(f"Invalid retention_days value {self.retention_days!r}; "
                                "old result files are not deleted")
            return 0
        if retention_days <= 0:
            return 0

        cutoff = time.time() - retention_days * 86400
        deleted = 0
        for pattern in self.RESULT_FILE_PATTERNS:
            for filepath in glob.glob(os.path.join(glob.escape(self.results_dir), pattern)):
                try:
                    if os.path.islink(filepath) or not os.path.isfile(filepath):
                        continue
                    if os.path.getmtime(filepath) < cutoff:
                        os.remove(filepath)
                        deleted += 1
                        self.logger.debug(f"Deleted old result file: {filepath}")
                except OSError as e:
                    self.logger.warning(f"Could not delete old result file {filepath}: {e}")

        if deleted:
            self.logger.info(f"Deleted {deleted} result file(s) older than "
                             f"{retention_days:g} days from {self.results_dir}")
        return deleted

    def generate_reports(self, summary: Dict[str, Any], metrics: List[Dict[str, Any]]) -> Dict[str, str]:
        """
        Generate all configured report formats.
        
        Args:
            summary: Summary statistics dictionary
            metrics: List of all metric records
            
        Returns:
            Dict mapping format to file path
        """
        timestamp = datetime.now().strftime(self.timestamp_format)
        report_files = {}
        
        formats = self.config.get('format', ['json'])
        
        if 'json' in formats:
            json_file = self.generate_json_report(summary, metrics, timestamp)
            if json_file:
                report_files['json'] = json_file
        
        if 'csv' in formats:
            csv_file = self.generate_csv_report(metrics, timestamp)
            if csv_file:
                report_files['csv'] = csv_file
        
        return report_files
    
    def generate_json_report(self, summary: Dict[str, Any], metrics: List[Dict[str, Any]], 
                            timestamp: str) -> str:
        """
        Generate JSON format report.
        
        Args:
            summary: Summary statistics dictionary
            metrics: List of all metric records
            timestamp: Timestamp string for filename
            
        Returns:
            str: Path to generated JSON file
        """
        try:
            filename = f"performance_test_{timestamp}.json"
            filepath = os.path.join(self.results_dir, filename)
            
            report_data = {
                'summary': summary,
                'detailed_metrics': metrics
            }
            
            with open(filepath, 'w') as f:
                json.dump(report_data, f, indent=2)
            
            self.logger.info(f"JSON report generated: {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"Failed to generate JSON report: {str(e)}")
            return ""
    
    def generate_csv_report(self, metrics: List[Dict[str, Any]], timestamp: str) -> str:
        """
        Generate CSV format report.
        
        Args:
            metrics: List of all metric records
            timestamp: Timestamp string for filename
            
        Returns:
            str: Path to generated CSV file
        """
        try:
            filename = f"performance_test_{timestamp}.csv"
            filepath = os.path.join(self.results_dir, filename)
            
            if not metrics:
                self.logger.warning("No metrics to write to CSV")
                return ""
            
            # Get all unique keys from metrics
            fieldnames = list(metrics[0].keys())
            
            with open(filepath, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(metrics)
            
            self.logger.info(f"CSV report generated: {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"Failed to generate CSV report: {str(e)}")
            return ""
    
    def generate_summary_report(self, summary: Dict[str, Any], timestamp: str) -> str:
        """
        Generate a text summary report.
        
        Args:
            summary: Summary statistics dictionary
            timestamp: Timestamp string for filename
            
        Returns:
            str: Path to generated text file
        """
        try:
            filename = f"performance_summary_{timestamp}.txt"
            filepath = os.path.join(self.results_dir, filename)
            
            with open(filepath, 'w') as f:
                f.write("="*80 + "\n")
                f.write("PERFORMANCE TEST SUMMARY\n")
                f.write("="*80 + "\n\n")
                
                if summary.get('test_start_time'):
                    f.write(f"Start Time: {summary['test_start_time']}\n")
                if summary.get('test_end_time'):
                    f.write(f"End Time: {summary['test_end_time']}\n")
                if summary.get('total_duration_seconds'):
                    f.write(f"Total Duration: {summary['total_duration_seconds']} seconds\n")
                    f.write(f"Operations/Second: {summary.get('operations_per_second', 0)}\n")
                
                f.write(f"\nTotal Operations: {summary['total_operations']}\n")
                
                f.write("\n" + "-"*80 + "\n")
                f.write("RESULTS BY DATABASE\n")
                f.write("-"*80 + "\n")
                
                for db_type, operations in summary.get('operations_by_database', {}).items():
                    f.write(f"\n{db_type.upper()}:\n")
                    f.write(f"  {'Operation':<15} {'Count':<8} {'Success':<8} {'Fail':<8} "
                           f"{'Avg(ms)':<10} {'Min(ms)':<10} {'Max(ms)':<10}\n")
                    f.write(f"  {'-'*15} {'-'*8} {'-'*8} {'-'*8} {'-'*10} {'-'*10} {'-'*10}\n")
                    
                    for operation, stats in operations.items():
                        f.write(f"  {operation:<15} {stats['total_count']:<8} {stats['success_count']:<8} "
                               f"{stats['failure_count']:<8} {stats['avg_duration_ms']:<10.2f} "
                               f"{stats['min_duration_ms']:<10.2f} {stats['max_duration_ms']:<10.2f}\n")
                
                f.write("\n" + "-"*80 + "\n")
                f.write("RESULTS BY OPERATION TYPE\n")
                f.write("-"*80 + "\n")
                
                for operation, databases in summary.get('operations_by_type', {}).items():
                    f.write(f"\n{operation.upper()}:\n")
                    f.write(f"  {'Database':<15} {'Count':<8} {'Success':<8} {'Fail':<8} "
                           f"{'Avg(ms)':<10} {'Min(ms)':<10} {'Max(ms)':<10}\n")
                    f.write(f"  {'-'*15} {'-'*8} {'-'*8} {'-'*8} {'-'*10} {'-'*10} {'-'*10}\n")
                    
                    for db_type, stats in databases.items():
                        f.write(f"  {db_type:<15} {stats['total_count']:<8} {stats['success_count']:<8} "
                               f"{stats['failure_count']:<8} {stats['avg_duration_ms']:<10.2f} "
                               f"{stats['min_duration_ms']:<10.2f} {stats['max_duration_ms']:<10.2f}\n")
                
                f.write("\n" + "="*80 + "\n")
            
            self.logger.info(f"Summary report generated: {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"Failed to generate summary report: {str(e)}")
            return ""

# Made with Bob
