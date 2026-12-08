#!/usr/bin/env python3
"""
Database Performance Testing Tool - Tkinter GUI
A native desktop GUI for managing and running database performance tests.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import json
import os
import sys
import threading
import subprocess
import time
from datetime import datetime
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))


class DatabaseTestGUI:
    """Main GUI application for database performance testing."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Database Performance Testing Tool")
        self.root.geometry("1200x800")
        
        # Configuration
        self.config_path = "config/config.json"
        self.config = self.load_config()
        
        # Test process
        self.test_process = None
        self.test_running = False
        
        # Results data
        self.current_result = None
        self.all_operations_data = []
        
        # Create GUI
        self.create_menu()
        self.create_notebook()
        self.create_status_bar()
        
        # Load initial data
        self.load_config_to_ui()
        
    def create_menu(self):
        """Create menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Load Config", command=self.load_config_file)
        file_menu.add_command(label="Save Config", command=self.save_config_file)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about)
        
    def create_notebook(self):
        """Create tabbed interface."""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create tabs
        self.create_config_tab()
        self.create_test_control_tab()
        self.create_monitoring_tab()
        self.create_results_tab()
        
    def create_config_tab(self):
        """Create configuration tab."""
        config_frame = ttk.Frame(self.notebook)
        self.notebook.add(config_frame, text="Configuration")
        
        # Create scrollable frame
        canvas = tk.Canvas(config_frame)
        scrollbar = ttk.Scrollbar(config_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Database configurations
        self.create_database_configs(scrollable_frame)
        
        # Test parameters
        self.create_test_params(scrollable_frame)
        
        # Save button
        save_btn = ttk.Button(scrollable_frame, text="Save Configuration", 
                             command=self.save_config_file)
        save_btn.pack(pady=10)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
    def create_database_configs(self, parent):
        """Create database configuration section."""
        # Oracle
        oracle_frame = ttk.LabelFrame(parent, text="Oracle Database", padding=10)
        oracle_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.oracle_enabled = tk.BooleanVar()
        ttk.Checkbutton(oracle_frame, text="Enabled", 
                       variable=self.oracle_enabled).grid(row=0, column=0, sticky=tk.W)
        
        ttk.Label(oracle_frame, text="Host:").grid(row=1, column=0, sticky=tk.W)
        self.oracle_host = ttk.Entry(oracle_frame, width=30)
        self.oracle_host.grid(row=1, column=1, padx=5, pady=2)
        
        ttk.Label(oracle_frame, text="Port:").grid(row=1, column=2, sticky=tk.W)
        self.oracle_port = ttk.Entry(oracle_frame, width=10)
        self.oracle_port.grid(row=1, column=3, padx=5, pady=2)
        
        ttk.Label(oracle_frame, text="Service Name:").grid(row=2, column=0, sticky=tk.W)
        self.oracle_service = ttk.Entry(oracle_frame, width=30)
        self.oracle_service.grid(row=2, column=1, padx=5, pady=2)
        
        ttk.Label(oracle_frame, text="Username:").grid(row=3, column=0, sticky=tk.W)
        self.oracle_user = ttk.Entry(oracle_frame, width=30)
        self.oracle_user.grid(row=3, column=1, padx=5, pady=2)
        
        ttk.Label(oracle_frame, text="Password:").grid(row=3, column=2, sticky=tk.W)
        self.oracle_pass = ttk.Entry(oracle_frame, width=30, show="*")
        self.oracle_pass.grid(row=3, column=3, padx=5, pady=2)
        
        # Parallel users button
        ttk.Button(oracle_frame, text="Configure Parallel Users",
                  command=lambda: self.configure_parallel_users('oracle')).grid(row=4, column=0, columnspan=2, pady=5, sticky=tk.W)
        
        # PostgreSQL
        postgres_frame = ttk.LabelFrame(parent, text="PostgreSQL Database", padding=10)
        postgres_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.postgres_enabled = tk.BooleanVar()
        ttk.Checkbutton(postgres_frame, text="Enabled", 
                       variable=self.postgres_enabled).grid(row=0, column=0, sticky=tk.W)
        
        ttk.Label(postgres_frame, text="Host:").grid(row=1, column=0, sticky=tk.W)
        self.postgres_host = ttk.Entry(postgres_frame, width=30)
        self.postgres_host.grid(row=1, column=1, padx=5, pady=2)
        
        ttk.Label(postgres_frame, text="Port:").grid(row=1, column=2, sticky=tk.W)
        self.postgres_port = ttk.Entry(postgres_frame, width=10)
        self.postgres_port.grid(row=1, column=3, padx=5, pady=2)
        
        ttk.Label(postgres_frame, text="Database:").grid(row=2, column=0, sticky=tk.W)
        self.postgres_db = ttk.Entry(postgres_frame, width=30)
        self.postgres_db.grid(row=2, column=1, padx=5, pady=2)
        
        ttk.Label(postgres_frame, text="Username:").grid(row=3, column=0, sticky=tk.W)
        self.postgres_user = ttk.Entry(postgres_frame, width=30)
        self.postgres_user.grid(row=3, column=1, padx=5, pady=2)
        
        ttk.Label(postgres_frame, text="Password:").grid(row=3, column=2, sticky=tk.W)
        self.postgres_pass = ttk.Entry(postgres_frame, width=30, show="*")
        self.postgres_pass.grid(row=3, column=3, padx=5, pady=2)
        
        # Parallel users button
        ttk.Button(postgres_frame, text="Configure Parallel Users",
                  command=lambda: self.configure_parallel_users('postgres')).grid(row=4, column=0, columnspan=2, pady=5, sticky=tk.W)
        
        # DB2
        db2_frame = ttk.LabelFrame(parent, text="DB2 Database", padding=10)
        db2_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.db2_enabled = tk.BooleanVar()
        ttk.Checkbutton(db2_frame, text="Enabled", 
                       variable=self.db2_enabled).grid(row=0, column=0, sticky=tk.W)
        
        ttk.Label(db2_frame, text="Host:").grid(row=1, column=0, sticky=tk.W)
        self.db2_host = ttk.Entry(db2_frame, width=30)
        self.db2_host.grid(row=1, column=1, padx=5, pady=2)
        
        ttk.Label(db2_frame, text="Port:").grid(row=1, column=2, sticky=tk.W)
        self.db2_port = ttk.Entry(db2_frame, width=10)
        self.db2_port.grid(row=1, column=3, padx=5, pady=2)
        
        ttk.Label(db2_frame, text="Database:").grid(row=2, column=0, sticky=tk.W)
        self.db2_db = ttk.Entry(db2_frame, width=30)
        self.db2_db.grid(row=2, column=1, padx=5, pady=2)
        
        ttk.Label(db2_frame, text="Username:").grid(row=3, column=0, sticky=tk.W)
        self.db2_user = ttk.Entry(db2_frame, width=30)
        self.db2_user.grid(row=3, column=1, padx=5, pady=2)
        
        ttk.Label(db2_frame, text="Password:").grid(row=3, column=2, sticky=tk.W)
        self.db2_pass = ttk.Entry(db2_frame, width=30, show="*")
        self.db2_pass.grid(row=3, column=3, padx=5, pady=2)
        
        # Parallel users button
        ttk.Button(db2_frame, text="Configure Parallel Users",
                  command=lambda: self.configure_parallel_users('db2')).grid(row=4, column=0, columnspan=2, pady=5, sticky=tk.W)
        
    def configure_parallel_users(self, db_type):
        """Open dialog to configure parallel users for a database."""
        # Create new window
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Configure Parallel Users - {db_type.upper()}")
        dialog.geometry("600x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Get current parallel users
        parallel_users = self.config.get('databases', {}).get(db_type, {}).get('parallel_users', [])
        
        # Instructions
        ttk.Label(dialog, text=f"Configure parallel test users for {db_type.upper()}:",
                 font=('TkDefaultFont', 10, 'bold')).pack(pady=10)
        ttk.Label(dialog, text="These users will run tests concurrently with the main user.").pack()
        
        # Frame for user list
        list_frame = ttk.Frame(dialog)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Treeview for users
        columns = ('Username', 'Password', 'Label')
        tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=10)
        
        tree.heading('Username', text='Username')
        tree.heading('Password', text='Password')
        tree.heading('Label', text='User Label')
        
        tree.column('Username', width=150)
        tree.column('Password', width=150)
        tree.column('Label', width=200)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Populate tree
        def refresh_tree():
            tree.delete(*tree.get_children())
            for user in parallel_users:
                tree.insert('', tk.END, values=(
                    user.get('username', ''),
                    '***' if user.get('password') else '',
                    user.get('user_label', '')
                ))
        
        refresh_tree()
        
        # Button frame
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(fill=tk.X, padx=10, pady=5)
        
        def add_user():
            """Add new parallel user."""
            add_dialog = tk.Toplevel(dialog)
            add_dialog.title("Add Parallel User")
            add_dialog.geometry("400x200")
            add_dialog.transient(dialog)
            add_dialog.grab_set()
            
            ttk.Label(add_dialog, text="Username:").grid(row=0, column=0, padx=10, pady=5, sticky=tk.W)
            username_entry = ttk.Entry(add_dialog, width=30)
            username_entry.grid(row=0, column=1, padx=10, pady=5)
            
            ttk.Label(add_dialog, text="Password:").grid(row=1, column=0, padx=10, pady=5, sticky=tk.W)
            password_entry = ttk.Entry(add_dialog, width=30, show="*")
            password_entry.grid(row=1, column=1, padx=10, pady=5)
            
            ttk.Label(add_dialog, text="User Label:").grid(row=2, column=0, padx=10, pady=5, sticky=tk.W)
            label_entry = ttk.Entry(add_dialog, width=30)
            label_entry.grid(row=2, column=1, padx=10, pady=5)
            
            def save_user():
                username = username_entry.get().strip()
                password = password_entry.get().strip()
                label = label_entry.get().strip()
                
                if not username or not password or not label:
                    messagebox.showwarning("Warning", "All fields are required!")
                    return
                
                parallel_users.append({
                    'username': username,
                    'password': password,
                    'user_label': label
                })
                refresh_tree()
                add_dialog.destroy()
            
            ttk.Button(add_dialog, text="Save", command=save_user).grid(row=3, column=0, columnspan=2, pady=10)
        
        def edit_user():
            """Edit selected parallel user."""
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Warning", "Please select a user to edit!")
                return
            
            index = tree.index(selection[0])
            user = parallel_users[index]
            
            edit_dialog = tk.Toplevel(dialog)
            edit_dialog.title("Edit Parallel User")
            edit_dialog.geometry("400x200")
            edit_dialog.transient(dialog)
            edit_dialog.grab_set()
            
            ttk.Label(edit_dialog, text="Username:").grid(row=0, column=0, padx=10, pady=5, sticky=tk.W)
            username_entry = ttk.Entry(edit_dialog, width=30)
            username_entry.insert(0, user.get('username', ''))
            username_entry.grid(row=0, column=1, padx=10, pady=5)
            
            ttk.Label(edit_dialog, text="Password:").grid(row=1, column=0, padx=10, pady=5, sticky=tk.W)
            password_entry = ttk.Entry(edit_dialog, width=30, show="*")
            password_entry.insert(0, user.get('password', ''))
            password_entry.grid(row=1, column=1, padx=10, pady=5)
            
            ttk.Label(edit_dialog, text="User Label:").grid(row=2, column=0, padx=10, pady=5, sticky=tk.W)
            label_entry = ttk.Entry(edit_dialog, width=30)
            label_entry.insert(0, user.get('user_label', ''))
            label_entry.grid(row=2, column=1, padx=10, pady=5)
            
            def save_changes():
                username = username_entry.get().strip()
                password = password_entry.get().strip()
                label = label_entry.get().strip()
                
                if not username or not password or not label:
                    messagebox.showwarning("Warning", "All fields are required!")
                    return
                
                parallel_users[index] = {
                    'username': username,
                    'password': password,
                    'user_label': label
                }
                refresh_tree()
                edit_dialog.destroy()
            
            ttk.Button(edit_dialog, text="Save", command=save_changes).grid(row=3, column=0, columnspan=2, pady=10)
        
        def delete_user():
            """Delete selected parallel user."""
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Warning", "Please select a user to delete!")
                return
            
            if messagebox.askyesno("Confirm", "Are you sure you want to delete this user?"):
                index = tree.index(selection[0])
                parallel_users.pop(index)
                refresh_tree()
        
        def save_and_close():
            """Save parallel users to config and close dialog."""
            if 'databases' not in self.config:
                self.config['databases'] = {}
            if db_type not in self.config['databases']:
                self.config['databases'][db_type] = {}
            
            self.config['databases'][db_type]['parallel_users'] = parallel_users
            messagebox.showinfo("Success", f"Parallel users for {db_type.upper()} updated!")
            dialog.destroy()
        
        ttk.Button(btn_frame, text="Add User", command=add_user).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Edit User", command=edit_user).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Delete User", command=delete_user).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Save & Close", command=save_and_close).pack(side=tk.RIGHT, padx=5)
        
    def create_test_params(self, parent):
        """Create test parameters section."""
        params_frame = ttk.LabelFrame(parent, text="Test Parameters", padding=10)
        params_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(params_frame, text="Execution Time (minutes):").grid(row=0, column=0, sticky=tk.W)
        self.exec_time = ttk.Entry(params_frame, width=10)
        self.exec_time.grid(row=0, column=1, padx=5, pady=2)
        
        ttk.Label(params_frame, text="Dataset Size:").grid(row=0, column=2, sticky=tk.W)
        self.dataset_size = ttk.Entry(params_frame, width=10)
        self.dataset_size.grid(row=0, column=3, padx=5, pady=2)
        
        ttk.Label(params_frame, text="Batch Size:").grid(row=1, column=0, sticky=tk.W)
        self.batch_size = ttk.Entry(params_frame, width=10)
        self.batch_size.grid(row=1, column=1, padx=5, pady=2)
        
        ttk.Label(params_frame, text="Commit Frequency:").grid(row=1, column=2, sticky=tk.W)
        self.commit_freq = ttk.Entry(params_frame, width=10)
        self.commit_freq.grid(row=1, column=3, padx=5, pady=2)
        
        self.parallel_databases = tk.BooleanVar()
        ttk.Checkbutton(params_frame, text="Run all databases in parallel",
                        variable=self.parallel_databases).grid(row=2, column=0, columnspan=4,
                                                               sticky=tk.W, pady=2)
        
    def create_test_control_tab(self):
        """Create test control tab."""
        control_frame = ttk.Frame(self.notebook)
        self.notebook.add(control_frame, text="Test Control")
        
        # Control buttons
        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(pady=20)
        
        self.start_btn = ttk.Button(btn_frame, text="Start Test", 
                                    command=self.start_test, width=15)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(btn_frame, text="Stop Test", 
                                   command=self.stop_test, width=15, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # Status display
        status_frame = ttk.LabelFrame(control_frame, text="Test Status", padding=10)
        status_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.status_text = scrolledtext.ScrolledText(status_frame, height=20, 
                                                     state=tk.DISABLED)
        self.status_text.pack(fill=tk.BOTH, expand=True)
        
    def create_monitoring_tab(self):
        """Create monitoring tab."""
        monitor_frame = ttk.Frame(self.notebook)
        self.notebook.add(monitor_frame, text="Monitoring")
        
        # Refresh button
        refresh_btn = ttk.Button(monitor_frame, text="Refresh Logs", 
                                command=self.refresh_logs)
        refresh_btn.pack(pady=5)
        
        # Log display
        log_frame = ttk.LabelFrame(monitor_frame, text="Test Logs", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=25)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
    def create_results_tab(self):
        """Create results tab."""
        results_frame = ttk.Frame(self.notebook)
        self.notebook.add(results_frame, text="Results")
        
        # Results list (left side)
        list_frame = ttk.Frame(results_frame)
        list_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        
        ttk.Label(list_frame, text="Available Results:").pack()
        
        self.results_listbox = tk.Listbox(list_frame, height=20, width=30)
        self.results_listbox.pack(fill=tk.BOTH, expand=True)
        self.results_listbox.bind('<<ListboxSelect>>', self.on_result_select)
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical",
                                 command=self.results_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.results_listbox.config(yscrollcommand=scrollbar.set)
        
        # Refresh button
        ttk.Button(list_frame, text="Refresh Results",
                  command=self.refresh_results).pack(pady=5)
        
        # Result display (right side)
        display_frame = ttk.Frame(results_frame)
        display_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create notebook for different views
        self.results_notebook = ttk.Notebook(display_frame)
        self.results_notebook.pack(fill=tk.BOTH, expand=True)
        
        # Summary tab
        self.create_summary_view()
        
        # Operations tab
        self.create_operations_view()
        
        # Load initial results
        self.refresh_results()
        
    def create_summary_view(self):
        """Create summary table view."""
        summary_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(summary_frame, text="Summary")
        
        # Summary info
        info_frame = ttk.Frame(summary_frame)
        info_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.summary_info = ttk.Label(info_frame, text="Select a result to view summary",
                                     font=('TkDefaultFont', 10, 'bold'))
        self.summary_info.pack()
        
        # Summary table
        table_frame = ttk.Frame(summary_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create Treeview
        columns = ('Database', 'Operation', 'Total', 'Success', 'Failed', 'Success Rate',
                  'Avg Time (ms)', 'Min Time (ms)', 'Max Time (ms)')
        
        self.summary_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=20)
        
        # Define headings
        for col in columns:
            self.summary_tree.heading(col, text=col, command=lambda c=col: self.sort_summary_column(c))
            if col in ['Total', 'Success', 'Failed']:
                self.summary_tree.column(col, width=80, anchor=tk.CENTER)
            elif col in ['Success Rate', 'Avg Time (ms)', 'Min Time (ms)', 'Max Time (ms)']:
                self.summary_tree.column(col, width=100, anchor=tk.CENTER)
            else:
                self.summary_tree.column(col, width=120, anchor=tk.W)
        
        # Add scrollbars
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.summary_tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.summary_tree.xview)
        self.summary_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.summary_tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
    def create_operations_view(self):
        """Create operations detail view."""
        ops_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(ops_frame, text="Operations Detail")
        
        # Filter controls
        filter_frame = ttk.Frame(ops_frame)
        filter_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(filter_frame, text="Show:").pack(side=tk.LEFT, padx=5)
        
        self.ops_filter = tk.StringVar(value="all")
        ttk.Radiobutton(filter_frame, text="All", variable=self.ops_filter,
                       value="all", command=self.filter_operations).pack(side=tk.LEFT)
        ttk.Radiobutton(filter_frame, text="Success", variable=self.ops_filter,
                       value="success", command=self.filter_operations).pack(side=tk.LEFT)
        ttk.Radiobutton(filter_frame, text="Failed", variable=self.ops_filter,
                       value="failed", command=self.filter_operations).pack(side=tk.LEFT)
        
        ttk.Label(filter_frame, text="  Limit:").pack(side=tk.LEFT, padx=(20, 5))
        self.ops_limit = tk.StringVar(value="1000")
        limit_combo = ttk.Combobox(filter_frame, textvariable=self.ops_limit,
                                   values=["100", "500", "1000", "5000", "10000"],
                                   width=10, state="readonly")
        limit_combo.pack(side=tk.LEFT)
        limit_combo.bind('<<ComboboxSelected>>', lambda e: self.load_operations_data())
        
        # Operations table
        table_frame = ttk.Frame(ops_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create Treeview
        columns = ('Timestamp', 'Database', 'Operation', 'Duration (ms)',
                  'Success', 'Worker', 'Error')
        
        self.ops_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=20)
        
        # Define headings
        col_widths = {
            'Timestamp': 180,
            'Database': 80,
            'Operation': 120,
            'Duration (ms)': 100,
            'Success': 70,
            'Worker': 150,
            'Error': 200
        }
        
        for col in columns:
            self.ops_tree.heading(col, text=col, command=lambda c=col: self.sort_ops_column(c))
            self.ops_tree.column(col, width=col_widths.get(col, 100), anchor=tk.W)
        
        # Add scrollbars
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.ops_tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.ops_tree.xview)
        self.ops_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.ops_tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Store all operations data for filtering
        self.all_operations_data = []
        
    def create_status_bar(self):
        """Create status bar."""
        self.status_bar = ttk.Label(self.root, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
    def load_config(self):
        """Load configuration from file."""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load config: {str(e)}")
        return {}
        
    def load_config_to_ui(self):
        """Load configuration values into UI."""
        if not self.config:
            return
            
        # Oracle
        oracle = self.config.get('databases', {}).get('oracle', {})
        self.oracle_enabled.set(oracle.get('enabled', False))
        self.oracle_host.insert(0, oracle.get('host', ''))
        self.oracle_port.insert(0, str(oracle.get('port', 1521)))
        self.oracle_service.insert(0, oracle.get('service_name', ''))
        self.oracle_user.insert(0, oracle.get('username', ''))
        self.oracle_pass.insert(0, oracle.get('password', ''))
        
        # PostgreSQL
        postgres = self.config.get('databases', {}).get('postgres', {})
        self.postgres_enabled.set(postgres.get('enabled', False))
        self.postgres_host.insert(0, postgres.get('host', ''))
        self.postgres_port.insert(0, str(postgres.get('port', 5432)))
        self.postgres_db.insert(0, postgres.get('database', ''))
        self.postgres_user.insert(0, postgres.get('username', ''))
        self.postgres_pass.insert(0, postgres.get('password', ''))
        
        # DB2
        db2 = self.config.get('databases', {}).get('db2', {})
        self.db2_enabled.set(db2.get('enabled', False))
        self.db2_host.insert(0, db2.get('host', ''))
        self.db2_port.insert(0, str(db2.get('port', 50000)))
        self.db2_db.insert(0, db2.get('database', ''))
        self.db2_user.insert(0, db2.get('username', ''))
        self.db2_pass.insert(0, db2.get('password', ''))
        
        # Test parameters
        params = self.config.get('test_parameters', {})
        self.exec_time.insert(0, str(params.get('execution_time_minutes', 20)))
        self.dataset_size.insert(0, str(params.get('dataset_size', 100000)))
        self.batch_size.insert(0, str(params.get('batch_size', 1000)))
        self.commit_freq.insert(0, str(params.get('commit_frequency', 100)))
        self.parallel_databases.set(bool(params.get('run_databases_in_parallel', False)))
        
    def save_config_file(self):
        """Save configuration to file."""
        try:
            # Update config from UI
            if 'databases' not in self.config:
                self.config['databases'] = {}
                
            # Oracle
            self.config['databases']['oracle'] = {
                'enabled': self.oracle_enabled.get(),
                'host': self.oracle_host.get(),
                'port': int(self.oracle_port.get()),
                'service_name': self.oracle_service.get(),
                'username': self.oracle_user.get(),
                'password': self.oracle_pass.get(),
                'schema_owner': self.oracle_user.get(),
                'parallel_users': self.config.get('databases', {}).get('oracle', {}).get('parallel_users', [])
            }
            
            # PostgreSQL
            self.config['databases']['postgres'] = {
                'enabled': self.postgres_enabled.get(),
                'host': self.postgres_host.get(),
                'port': int(self.postgres_port.get()),
                'database': self.postgres_db.get(),
                'username': self.postgres_user.get(),
                'password': self.postgres_pass.get(),
                'schema_owner': 'public',
                'parallel_users': self.config.get('databases', {}).get('postgres', {}).get('parallel_users', [])
            }
            
            # DB2
            self.config['databases']['db2'] = {
                'enabled': self.db2_enabled.get(),
                'host': self.db2_host.get(),
                'port': int(self.db2_port.get()),
                'database': self.db2_db.get(),
                'username': self.db2_user.get(),
                'password': self.db2_pass.get(),
                'schema_owner': self.db2_user.get(),
                'parallel_users': self.config.get('databases', {}).get('db2', {}).get('parallel_users', [])
            }
            
            # Test parameters
            if 'test_parameters' not in self.config:
                self.config['test_parameters'] = {}
                
            self.config['test_parameters']['execution_time_minutes'] = int(self.exec_time.get())
            self.config['test_parameters']['dataset_size'] = int(self.dataset_size.get())
            self.config['test_parameters']['batch_size'] = int(self.batch_size.get())
            self.config['test_parameters']['commit_frequency'] = int(self.commit_freq.get())
            self.config['test_parameters']['run_databases_in_parallel'] = self.parallel_databases.get()
            
            # Save to file
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
                
            messagebox.showinfo("Success", "Configuration saved successfully!")
            self.update_status("Configuration saved")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save config: {str(e)}")
            
    def load_config_file(self):
        """Load configuration from file dialog."""
        filename = filedialog.askopenfilename(
            title="Select Configuration File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            self.config_path = filename
            self.config = self.load_config()
            self.load_config_to_ui()
            self.update_status(f"Loaded config from {filename}")
            
    def start_test(self):
        """Start performance test."""
        if self.test_running:
            messagebox.showwarning("Warning", "Test is already running!")
            return
            
        # Save config first
        self.save_config_file()
        
        # Update UI
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.test_running = True
        
        # Clear status
        self.status_text.config(state=tk.NORMAL)
        self.status_text.delete(1.0, tk.END)
        self.status_text.insert(tk.END, f"Starting test at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        self.status_text.config(state=tk.DISABLED)
        
        # Start test in thread
        thread = threading.Thread(target=self.run_test)
        thread.daemon = True
        thread.start()
        
        self.update_status("Test running...")
        
    def run_test(self):
        """Run the test process."""
        try:
            # Run main.py
            self.test_process = subprocess.Popen(
                [sys.executable, 'main.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            # Read output
            if self.test_process.stdout:
                for line in self.test_process.stdout:
                    self.status_text.config(state=tk.NORMAL)
                    self.status_text.insert(tk.END, line)
                    self.status_text.see(tk.END)
                    self.status_text.config(state=tk.DISABLED)
                    self.root.update()
                
            self.test_process.wait()
            
            # Test completed
            self.status_text.config(state=tk.NORMAL)
            self.status_text.insert(tk.END, f"\nTest completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            self.status_text.config(state=tk.DISABLED)
            
        except Exception as e:
            self.status_text.config(state=tk.NORMAL)
            self.status_text.insert(tk.END, f"\nError: {str(e)}\n")
            self.status_text.config(state=tk.DISABLED)
            
        finally:
            self.test_running = False
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.update_status("Test completed")
            self.refresh_results()
            
    def stop_test(self):
        """Stop running test."""
        if self.test_process:
            self.test_process.terminate()
            self.test_running = False
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.update_status("Test stopped")
            
    def refresh_logs(self):
        """Refresh log display."""
        try:
            # Find latest log file
            log_dir = Path('logs')
            if not log_dir.exists():
                return
                
            log_files = sorted(log_dir.glob('performance_test_*.log'), 
                             key=os.path.getmtime, reverse=True)
            
            if log_files:
                with open(log_files[0], 'r') as f:
                    content = f.read()
                    self.log_text.delete(1.0, tk.END)
                    self.log_text.insert(tk.END, content)
                    self.log_text.see(tk.END)
                    
                self.update_status(f"Loaded log: {log_files[0].name}")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load logs: {str(e)}")
            
    def refresh_results(self):
        """Refresh results list."""
        try:
            self.results_listbox.delete(0, tk.END)
            
            results_dir = Path('results')
            if not results_dir.exists():
                return
                
            # Get all result files
            result_files = sorted(results_dir.glob('performance_test_*.json'), 
                                key=os.path.getmtime, reverse=True)
            
            for file in result_files:
                self.results_listbox.insert(tk.END, file.name)
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load results: {str(e)}")
            
    def on_result_select(self, event):
        """Handle result selection."""
        selection = self.results_listbox.curselection()
        if not selection:
            return
            
        filename = self.results_listbox.get(selection[0])
        
        # Load JSON file
        if filename.endswith('.json'):
            self.load_json_result(filename)
        
    def load_json_result(self, filename):
        """Load and display JSON result file."""
        filepath = Path('results') / filename
        
        try:
            # Update status
            self.update_status(f"Loading {filename}...")
            self.root.update()
            
            # Only load the summary part, not detailed_metrics to save memory
            with open(filepath, 'r') as f:
                data = json.load(f)
                # Only keep summary, discard detailed_metrics to save memory
                self.current_result = {'summary': data.get('summary', {})}
            
            # Update summary view
            self.update_summary_view()
            
            # Load operations data from CSV
            csv_filename = filename.replace('.json', '.csv')
            self.load_operations_data(csv_filename)
            
            self.update_status(f"Loaded {filename}")
            
        except MemoryError:
            messagebox.showerror("Error", f"File too large to load: {filename}\nTry viewing the CSV file directly.")
            self.update_status("Error: File too large")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load result: {str(e)}")
            self.update_status(f"Error loading file")
            
    def update_summary_view(self):
        """Update summary table with current result data."""
        # Clear existing data
        for item in self.summary_tree.get_children():
            self.summary_tree.delete(item)
        
        if not self.current_result:
            return
        
        # Update summary info
        summary = self.current_result.get('summary', {})
        start_time = summary.get('test_start_time', 'N/A')
        end_time = summary.get('test_end_time', 'N/A')
        duration = summary.get('total_duration_seconds', 0)
        total_ops = summary.get('total_operations', 0)
        
        info_text = (f"Test Period: {start_time} to {end_time} | "
                    f"Duration: {duration:.2f}s | Total Operations: {total_ops:,}")
        self.summary_info.config(text=info_text)
        
        # Populate table
        operations = summary.get('operations_by_type', {})
        
        for op_type, databases in operations.items():
            for db_name, stats in databases.items():
                total = stats.get('total_count', 0)
                success = stats.get('success_count', 0)
                failed = stats.get('failure_count', 0)
                success_rate = stats.get('success_rate', 0)
                avg_time = stats.get('avg_duration_ms', 0)
                min_time = stats.get('min_duration_ms', 0)
                max_time = stats.get('max_duration_ms', 0)
                
                self.summary_tree.insert('', tk.END, values=(
                    db_name,
                    op_type,
                    f"{total:,}",
                    f"{success:,}",
                    f"{failed:,}",
                    f"{success_rate:.2f}%",
                    f"{avg_time:.2f}",
                    f"{min_time:.2f}",
                    f"{max_time:.2f}"
                ))
    
    def load_operations_data(self, csv_filename=None):
        """Load operations data from CSV file."""
        if csv_filename is None:
            # Use current selection
            selection = self.results_listbox.curselection()
            if not selection:
                return
            filename = self.results_listbox.get(selection[0])
            csv_filename = filename.replace('.json', '.csv')
        
        filepath = Path('results') / csv_filename
        
        try:
            import csv
            import os
            
            # Check file size
            file_size_mb = os.path.getsize(filepath) / (1024 * 1024)
            
            self.update_status(f"Loading operations data ({file_size_mb:.1f} MB)...")
            self.root.update()
            
            self.all_operations_data = []
            
            with open(filepath, 'r') as f:
                reader = csv.DictReader(f)
                limit = int(self.ops_limit.get())
                count = 0
                
                for row in reader:
                    if count >= limit:
                        break
                    self.all_operations_data.append(row)
                    count += 1
                    
                    # Update progress every 1000 rows
                    if count % 1000 == 0:
                        self.update_status(f"Loading operations: {count}/{limit}...")
                        self.root.update()
            
            # Apply current filter
            self.filter_operations()
            
            self.update_status(f"Loaded {count} operations")
            
        except MemoryError:
            messagebox.showerror("Error", f"File too large to load: {csv_filename}\nTry reducing the limit or viewing the file directly.")
            self.update_status("Error: File too large")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load operations data: {str(e)}")
            self.update_status("Error loading operations")
    
    def filter_operations(self):
        """Filter operations based on selected filter."""
        # Clear existing data
        for item in self.ops_tree.get_children():
            self.ops_tree.delete(item)
        
        filter_value = self.ops_filter.get()
        
        for row in self.all_operations_data:
            success = row.get('success', 'True')
            
            # Apply filter
            if filter_value == "success" and success != "True":
                continue
            elif filter_value == "failed" and success == "True":
                continue
            
            # Add to tree
            timestamp = row.get('timestamp', '')
            db_type = row.get('db_type', '')
            operation = row.get('operation', '')
            duration = row.get('duration_ms', '')
            worker = row.get('worker_label', '')
            error = row.get('error_message', '')
            
            # Format values
            try:
                duration_val = float(duration)
                duration_str = f"{duration_val:.2f}"
            except:
                duration_str = duration
            
            success_str = "✓" if success == "True" else "✗"
            
            # Color code by success
            tags = ('success',) if success == "True" else ('failed',)
            
            self.ops_tree.insert('', tk.END, values=(
                timestamp,
                db_type,
                operation,
                duration_str,
                success_str,
                worker,
                error
            ), tags=tags)
        
        # Configure tags for coloring
        self.ops_tree.tag_configure('success', foreground='green')
        self.ops_tree.tag_configure('failed', foreground='red')
    
    def sort_summary_column(self, col):
        """Sort summary table by column."""
        # Get all items
        items = [(self.summary_tree.set(item, col), item)
                for item in self.summary_tree.get_children('')]
        
        # Sort items
        try:
            # Try numeric sort
            items.sort(key=lambda x: float(str(x[0]).replace(',', '').replace('%', '')))
        except:
            # Fall back to string sort
            items.sort(key=lambda x: str(x[0]))
        
        # Rearrange items
        for index, (val, item) in enumerate(items):
            self.summary_tree.move(item, '', index)
    
    def sort_ops_column(self, col):
        """Sort operations table by column."""
        # Get all items
        items = [(self.ops_tree.set(item, col), item)
                for item in self.ops_tree.get_children('')]
        
        # Sort items
        try:
            # Try numeric sort for duration
            if 'Duration' in col:
                items.sort(key=lambda x: float(str(x[0])) if x[0] else 0)
            else:
                items.sort(key=lambda x: str(x[0]))
        except:
            # Fall back to string sort
            items.sort(key=lambda x: str(x[0]))
        
        # Rearrange items
        for index, (val, item) in enumerate(items):
            self.ops_tree.move(item, '', index)
            
    def update_status(self, message):
        """Update status bar."""
        self.status_bar.config(text=message)
        
    def show_about(self):
        """Show about dialog."""
        messagebox.showinfo(
            "About",
            "Database Performance Testing Tool\n\n"
            "A comprehensive tool for testing database performance\n"
            "across Oracle, PostgreSQL, and DB2.\n\n"
            "Version 1.0"
        )


def _ensure_display() -> None:
    """
    Make sure a display is available. If $DISPLAY is not set (for example when
    started from an IDE run configuration or a service) but a local X server
    socket exists, use the first one.
    """
    if os.environ.get('DISPLAY'):
        return
    x11_dir = Path('/tmp/.X11-unix')
    if x11_dir.is_dir():
        sockets = sorted(p.name for p in x11_dir.iterdir() if p.name.startswith('X'))
        if sockets:
            os.environ['DISPLAY'] = ':' + sockets[0][1:]


def main():
    """Main entry point."""
    _ensure_display()
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        print(f"ERROR: Cannot open the GUI window: {exc}\n"
              "The GUI needs a graphical desktop session.\n"
              "  - Start it from a terminal inside your desktop session, or\n"
              "  - over SSH use 'ssh -X' (or -Y), or\n"
              "  - in PyCharm add the environment variable DISPLAY (value of 'echo $DISPLAY' "
              "in a desktop terminal, e.g. :0) to the run configuration.\n"
              "Without a display use the command line instead: python main.py",
              file=sys.stderr)
        sys.exit(1)
    app = DatabaseTestGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()

# Made with Bob
