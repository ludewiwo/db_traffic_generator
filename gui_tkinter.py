#!/usr/bin/env python3
"""
Database Performance Testing Tool - Tkinter GUI
A native desktop GUI for managing and running database performance tests.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import json
import os
import re
import sys
import threading
import queue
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
        self.stop_requested = False
        
        # Results data
        self.current_result = None
        self.all_operations_data = []
        
        # Create GUI
        self.apply_button_style()
        self.create_menu()
        self.create_notebook()
        self.create_status_bar()
        
        # Load initial data
        self.load_config_to_ui()
        
    # Dark buttons with white text (contrast ratio 8.7:1 with white text)
    BUTTON_BG = '#1f4e79'
    BUTTON_BG_ACTIVE = '#2b6cb0'     # mouse over
    BUTTON_BG_PRESSED = '#12304d'
    BUTTON_BG_DISABLED = '#6b7280'
    BUTTON_FG = '#ffffff'
    BUTTON_FG_DISABLED = '#e5e7eb'

    def apply_button_style(self):
        """Give all buttons a dark background so they stand out from the window."""
        style = ttk.Style(self.root)
        style.configure('TButton', background=self.BUTTON_BG, foreground=self.BUTTON_FG,
                        padding=(10, 4), borderwidth=1, relief='raised', focuscolor=self.BUTTON_FG)
        style.map('TButton',
                  background=[('disabled', self.BUTTON_BG_DISABLED),
                              ('pressed', self.BUTTON_BG_PRESSED),
                              ('active', self.BUTTON_BG_ACTIVE)],
                  foreground=[('disabled', self.BUTTON_FG_DISABLED)],
                  relief=[('pressed', 'sunken')])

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
        
    # Supported database types: label, default port and the name of the database field
    CONNECTION_TYPES = {
        'oracle': {'label': 'Oracle', 'port': 1521, 'db_label': 'Service Name', 'db_key': 'service_name'},
        'postgres': {'label': 'PostgreSQL', 'port': 5432, 'db_label': 'Database', 'db_key': 'database'},
        'db2': {'label': 'DB2', 'port': 50000, 'db_label': 'Database', 'db_key': 'database'},
    }
    # Settings of a connection that the GUI edits itself; all other settings are kept as they are
    MANAGED_CONNECTION_KEYS = {'type', 'enabled', 'host', 'port', 'service_name', 'database',
                               'username', 'password', 'schema_owner', 'parallel_users'}
    CONNECTION_NAME_PATTERN = r'^[A-Za-z0-9_.-]{1,40}$'

    def create_database_configs(self, parent):
        """Create the database connections section (one frame per configured connection)."""
        self.connection_widgets = {}        # connection name -> widgets and values
        self.unmanaged_connections = {}     # connections with an unsupported type are kept untouched
        
        section = ttk.LabelFrame(parent, text="Database Connections", padding=10)
        section.pack(fill=tk.X, padx=10, pady=5)
        
        toolbar = ttk.Frame(section)
        toolbar.pack(fill=tk.X)
        ttk.Button(toolbar, text="Add Connection", command=self.add_connection).pack(side=tk.LEFT)
        ttk.Label(toolbar, text="  Several connections of the same database type are possible."
                  ).pack(side=tk.LEFT)
        
        self.connections_container = ttk.Frame(section)
        self.connections_container.pack(fill=tk.X, pady=(5, 0))
        
    def rebuild_connection_frames(self):
        """Create the connection frames from the loaded configuration."""
        for widgets in self.connection_widgets.values():
            widgets['frame'].destroy()
        self.connection_widgets = {}
        self.unmanaged_connections = {}
        
        for name, conn_config in self.config.get('databases', {}).items():
            db_type = str(conn_config.get('type') or name).lower()
            if db_type in self.CONNECTION_TYPES:
                self.add_connection_frame(name, db_type, conn_config)
            else:
                self.unmanaged_connections[name] = conn_config
        
    def add_connection_frame(self, name, db_type, conn_config):
        """Create the frame for one connection and register its widgets."""
        info = self.CONNECTION_TYPES[db_type]
        frame = ttk.LabelFrame(self.connections_container, text=f"{name} ({info['label']})", padding=10)
        frame.pack(fill=tk.X, padx=5, pady=5)
        
        widgets = {
            'frame': frame,
            'type': db_type,
            'enabled': tk.BooleanVar(value=bool(conn_config.get('enabled', False))),
            'parallel_users': [dict(user) for user in conn_config.get('parallel_users', [])],
            'extra': {k: v for k, v in conn_config.items() if k not in self.MANAGED_CONNECTION_KEYS},
        }
        
        ttk.Checkbutton(frame, text="Enabled", variable=widgets['enabled']
                        ).grid(row=0, column=0, sticky=tk.W)
        
        def add_entry(key, label, row, column, width, value, show=None):
            ttk.Label(frame, text=label).grid(row=row, column=column, sticky=tk.W)
            entry = ttk.Entry(frame, width=width, show=show) if show else ttk.Entry(frame, width=width)
            entry.insert(0, str(value))
            entry.grid(row=row, column=column + 1, padx=5, pady=2)
            widgets[key] = entry
        
        add_entry('host', "Host:", 1, 0, 30, conn_config.get('host', ''))
        add_entry('port', "Port:", 1, 2, 10, conn_config.get('port', info['port']))
        add_entry('database', f"{info['db_label']}:", 2, 0, 30, conn_config.get(info['db_key'], ''))
        add_entry('username', "Username:", 3, 0, 30, conn_config.get('username', ''))
        add_entry('password', "Password:", 3, 2, 30, conn_config.get('password', ''), show="*")
        
        ttk.Button(frame, text="Configure Parallel Users",
                   command=lambda n=name: self.configure_parallel_users(n)
                   ).grid(row=4, column=0, columnspan=2, pady=5, sticky=tk.W)
        ttk.Button(frame, text="Delete Connection",
                   command=lambda n=name: self.delete_connection(n)
                   ).grid(row=4, column=2, columnspan=2, pady=5, sticky=tk.E)
        
        self.connection_widgets[name] = widgets
        
    def try_add_connection(self, name, type_label):
        """
        Add a new, empty connection. Returns an error message if the input is invalid,
        otherwise None.
        """
        name = name.strip()
        if not re.match(self.CONNECTION_NAME_PATTERN, name):
            return "The name must have 1-40 characters: letters, digits, '_', '-' or '.'."
        existing = {n.lower() for n in list(self.connection_widgets) + list(self.unmanaged_connections)}
        if name.lower() in existing:
            return f"A connection named '{name}' already exists."
        db_type = next((key for key, info in self.CONNECTION_TYPES.items()
                        if info['label'] == type_label), None)
        if db_type is None:
            return "Please select a database type."
        
        self.add_connection_frame(name, db_type, {'enabled': True})
        self.update_status(f"Connection '{name}' added - click Save Configuration to store it")
        return None
        
    def add_connection(self):
        """Ask for a name and a database type, then add a new connection."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Connection")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="Connection name:").grid(row=0, column=0, padx=10, pady=5, sticky=tk.W)
        name_entry = ttk.Entry(dialog, width=30)
        name_entry.grid(row=0, column=1, padx=10, pady=5)
        
        ttk.Label(dialog, text="Database type:").grid(row=1, column=0, padx=10, pady=5, sticky=tk.W)
        type_combo = ttk.Combobox(dialog, width=27, state="readonly",
                                  values=[info['label'] for info in self.CONNECTION_TYPES.values()])
        type_combo.current(1)
        type_combo.grid(row=1, column=1, padx=10, pady=5)
        
        def suggest_name(event=None):
            if name_entry.get().strip() and not getattr(name_entry, '_suggested', False):
                return
            type_key = next(k for k, i in self.CONNECTION_TYPES.items() if i['label'] == type_combo.get())
            taken = {n.lower() for n in list(self.connection_widgets) + list(self.unmanaged_connections)}
            number, suggestion = 1, type_key
            while suggestion.lower() in taken:
                number += 1
                suggestion = f"{type_key}_{number}"
            name_entry.delete(0, tk.END)
            name_entry.insert(0, suggestion)
            name_entry._suggested = True
        
        type_combo.bind('<<ComboboxSelected>>', suggest_name)
        suggest_name()
        
        def create():
            error = self.try_add_connection(name_entry.get(), type_combo.get())
            if error:
                messagebox.showwarning("Warning", error, parent=dialog)
                return
            dialog.destroy()
        
        buttons = ttk.Frame(dialog)
        buttons.grid(row=2, column=0, columnspan=2, pady=10)
        ttk.Button(buttons, text="Add", command=create).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
        name_entry.focus_set()
        
    def delete_connection(self, name):
        """Remove a connection after confirmation, also from the configuration file."""
        if not messagebox.askyesno(
                "Confirm",
                f"Delete connection '{name}' from the configuration file?\n\n"
                "Test objects in the database are not touched. "
                "Other unsaved changes in this window are kept."):
            return
        self.remove_connection(name)
        try:
            removed = self.remove_connection_from_file(name)
        except Exception as e:
            messagebox.showerror("Error", f"Connection '{name}' was removed from the window, "
                                          f"but the configuration file could not be updated: {e}")
            return
        self.update_status(f"Connection '{name}' deleted" +
                           ("" if removed else " (it was not saved in the configuration file yet)"))
        
    def remove_connection(self, name):
        """Remove the frame and the values of a connection."""
        widgets = self.connection_widgets.pop(name, None)
        if widgets:
            widgets['frame'].destroy()
        self.config.get('databases', {}).pop(name, None)
        
    def remove_connection_from_file(self, name):
        """
        Delete one connection from the configuration file; nothing else in the file is changed.
        Returns True if the connection was in the file.
        """
        if not os.path.exists(self.config_path):
            return False
        with open(self.config_path, 'r') as f:
            file_config = json.load(f)
        if name not in file_config.get('databases', {}):
            return False
        del file_config['databases'][name]
        with open(self.config_path, 'w') as f:
            json.dump(file_config, f, indent=2)
        return True
        
    def collect_connection_config(self, name, widgets):
        """Build the configuration of one connection from its widgets."""
        db_type = widgets['type']
        info = self.CONNECTION_TYPES[db_type]
        try:
            port = int(widgets['port'].get())
        except ValueError:
            raise ValueError(f"Connection '{name}': the port must be a number")
        
        username = widgets['username'].get()
        conn_config = dict(widgets['extra'])
        conn_config.update({
            'type': db_type,
            'enabled': widgets['enabled'].get(),
            'host': widgets['host'].get(),
            'port': port,
            info['db_key']: widgets['database'].get(),
            'username': username,
            'password': widgets['password'].get(),
            'schema_owner': 'public' if db_type == 'postgres' else username,
            'parallel_users': widgets['parallel_users'],
        })
        return conn_config
        
    def configure_parallel_users(self, name):
        """Open dialog to configure parallel users for a connection."""
        # Create new window
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Configure Parallel Users - {name}")
        dialog.geometry("600x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Get current parallel users
        parallel_users = [dict(user) for user in self.connection_widgets[name]['parallel_users']]
        
        # Instructions
        ttk.Label(dialog, text=f"Configure parallel test users for {name}:",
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
            if name in self.connection_widgets:
                self.connection_widgets[name]['parallel_users'] = parallel_users
            messagebox.showinfo("Success", f"Parallel users for {name} updated!")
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
        
        ttk.Label(params_frame, text="Keep results (days):").grid(row=2, column=0, sticky=tk.W)
        self.retention_days = ttk.Entry(params_frame, width=10)
        self.retention_days.grid(row=2, column=1, padx=5, pady=2)
        ttk.Label(params_frame, text="Older result files are deleted at test start (0 = keep all)"
                  ).grid(row=2, column=2, columnspan=2, sticky=tk.W)
        
        self.parallel_databases = tk.BooleanVar()
        ttk.Checkbutton(params_frame, text="Run all databases in parallel",
                        variable=self.parallel_databases).grid(row=3, column=0, columnspan=4,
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
        
        # Manual cleanup of leftover test objects
        ttk.Button(list_frame, text="Manual Cleanup...",
                  command=self.open_manual_cleanup).pack(pady=5)
        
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
        columns = ('Connection', 'Operation', 'Total', 'Success', 'Failed', 'Success Rate',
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
        columns = ('Timestamp', 'Connection', 'Database', 'Operation', 'Duration (ms)',
                  'Success', 'Worker', 'Error')
        
        self.ops_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=20)
        
        # Define headings
        col_widths = {
            'Timestamp': 180,
            'Connection': 120,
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
            
        # Database connections
        self.rebuild_connection_frames()
        
        # Test parameters
        params = self.config.get('test_parameters', {})
        self.exec_time.insert(0, str(params.get('execution_time_minutes', 20)))
        self.dataset_size.insert(0, str(params.get('dataset_size', 100000)))
        self.batch_size.insert(0, str(params.get('batch_size', 1000)))
        self.commit_freq.insert(0, str(params.get('commit_frequency', 100)))
        self.parallel_databases.set(bool(params.get('run_databases_in_parallel', False)))
        self.retention_days.delete(0, tk.END)
        self.retention_days.insert(0, str(self.config.get('output', {}).get('retention_days', 10)))
        
    def save_config_file(self):
        """Save configuration to file."""
        try:
            # Database connections: connections of an unsupported type are kept as they are
            databases = {}
            for name, widgets in self.connection_widgets.items():
                databases[name] = self.collect_connection_config(name, widgets)
            for name, conn_config in self.unmanaged_connections.items():
                databases[name] = conn_config
            if not databases:
                raise ValueError("Add at least one database connection")
            self.config['databases'] = databases
            
            # Test parameters
            if 'test_parameters' not in self.config:
                self.config['test_parameters'] = {}
                
            self.config['test_parameters']['execution_time_minutes'] = int(self.exec_time.get())
            self.config['test_parameters']['dataset_size'] = int(self.dataset_size.get())
            self.config['test_parameters']['batch_size'] = int(self.batch_size.get())
            self.config['test_parameters']['commit_frequency'] = int(self.commit_freq.get())
            self.config['test_parameters']['run_databases_in_parallel'] = self.parallel_databases.get()
            
            # Results retention (output section)
            retention_days = int(self.retention_days.get())
            if retention_days < 0:
                raise ValueError("Keep results (days) must be 0 or greater")
            self.config.setdefault('output', {})['retention_days'] = retention_days
            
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
        self.stop_btn.config(state=tk.NORMAL, text="Stop Test")
        self.stop_requested = False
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
            self.status_text.insert(tk.END, f"\nTest {'stopped' if getattr(self, 'stop_requested', False) else 'completed'} at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            self.status_text.config(state=tk.DISABLED)
            
        except Exception as e:
            self.status_text.config(state=tk.NORMAL)
            self.status_text.insert(tk.END, f"\nError: {str(e)}\n")
            self.status_text.config(state=tk.DISABLED)
            
        finally:
            was_stopped = getattr(self, 'stop_requested', False)
            self.test_running = False
            self.stop_requested = False
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED, text="Stop Test")
            self.update_status("Test stopped" if was_stopped else "Test completed")
            self.refresh_results()
            
    def stop_test(self):
        """
        Stop the running test.

        The first click sends SIGTERM: main.py ends the workers, cleans up the test objects
        (tables, views, indexes, roles, test_user_* users) and writes the reports. The
        Start button is enabled again when the process has ended. A second click
        ("Force Stop") kills the process at once, without the cleanup.
        """
        process = self.test_process
        if not process or process.poll() is not None:
            return
        
        if getattr(self, 'stop_requested', False):
            process.kill()
            self.append_status("\nForce stop: process killed, test objects were NOT cleaned up. "
                               "Run 'python manual_cleanup.py' to remove them.\n")
            self.update_status("Test killed (no cleanup)")
            return
        
        self.stop_requested = True
        process.terminate()
        self.stop_btn.config(text="Force Stop")
        self.append_status("\nStop requested: waiting for the test to clean up the test objects "
                           "(click Force Stop to kill the process without cleanup)...\n")
        self.update_status("Stopping test, cleaning up...")

    def append_status(self, text):
        """Add a line to the test status window."""
        self.status_text.config(state=tk.NORMAL)
        self.status_text.insert(tk.END, text)
        self.status_text.see(tk.END)
        self.status_text.config(state=tk.DISABLED)
            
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
            
    # The JSON report is written as {"summary": {...}, "detailed_metrics": [...]}. The summary is
    # at the start of the file, the (possibly very large) detail list follows it.
    RESULT_DETAILS_MARKER = '"detailed_metrics"'
    RESULT_HEAD_LIMIT = 8 * 1024 * 1024     # the summary is read from the first 8 MB at most
    
    @classmethod
    def read_result_summary(cls, filepath):
        """
        Read only the summary of a JSON report, without loading the detailed metrics.

        Returns {'summary': {...}} or None if the file is not a readable report: not valid JSON,
        cut off (for example when the process was killed while writing), no summary, or a summary
        without any operation.
        """
        try:
            size = os.path.getsize(filepath)
            with open(filepath, 'r', encoding='utf-8') as f:
                head = ''
                while len(head) < cls.RESULT_HEAD_LIMIT and cls.RESULT_DETAILS_MARKER not in head:
                    chunk = f.read(1024 * 1024)
                    if not chunk:
                        break
                    head += chunk
            
            position = head.find(cls.RESULT_DETAILS_MARKER)
            if position >= 0:
                # A complete report ends with the closing brace of the document
                with open(filepath, 'rb') as f:
                    f.seek(max(0, size - 64))
                    if not f.read().rstrip().endswith(b'}'):
                        return None
                head = head[:position].rstrip()
                data = json.loads(head.rstrip(',') + '}')
            elif size <= cls.RESULT_HEAD_LIMIT:
                data = json.loads(head)
            else:
                return None
            
            summary = data.get('summary') if isinstance(data, dict) else None
            if (not isinstance(summary, dict) or not summary.get('total_operations')
                    or not summary.get('operations_by_type')):
                return None
            return {'summary': summary}
        except (OSError, ValueError, MemoryError):
            return None
    
    def find_result_files(self):
        """
        Return (readable, unreadable) lists of JSON report paths in the results directory,
        newest first. The check is cached per file (modification time and size).
        """
        if not hasattr(self, '_result_check_cache'):
            self._result_check_cache = {}
        results_dir = Path('results')
        if not results_dir.exists():
            return [], []
        
        readable, unreadable = [], []
        files = sorted(results_dir.glob('performance_test_*.json'), key=os.path.getmtime, reverse=True)
        for file in files:
            stat = file.stat()
            key = (stat.st_mtime, stat.st_size)
            cached = self._result_check_cache.get(file.name)
            if cached is None or cached[0] != key:
                cached = (key, self.read_result_summary(file) is not None)
                self._result_check_cache[file.name] = cached
            (readable if cached[1] else unreadable).append(file)
        return readable, unreadable
    
    def refresh_results(self):
        """Refresh the results list. Reports that cannot be read are not listed."""
        try:
            self.results_listbox.delete(0, tk.END)
            
            readable, unreadable = self.find_result_files()
            for file in readable:
                self.results_listbox.insert(tk.END, file.name)
            
            # The status bar does not exist yet while the window is being built
            if unreadable and hasattr(self, 'status_bar'):
                self.update_status(f"{len(readable)} results listed, {len(unreadable)} unreadable "
                                   "(empty or incomplete) result file(s) hidden")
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
            
            # Only the summary is read; the detailed metrics (up to hundreds of MB) are skipped
            result = self.read_result_summary(filepath)
            if result is None:
                messagebox.showwarning("Warning", f"{filename} is empty or incomplete and cannot be shown.")
                self.update_status(f"{filename} is not readable")
                self.refresh_results()
                return
            self.current_result = result
            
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
            
            if not filepath.exists():
                # Reports written with format ["json"] have no CSV with the single operations
                self.all_operations_data = []
                self.filter_operations()
                self.update_status(f"No operations file ({csv_filename}); the summary is shown")
                return
            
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
            # Result files from older versions have no connection column
            connection = row.get('connection') or db_type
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
                connection,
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
            
    def get_cleanup_connections(self):
        """Names of the connections stored in the configuration file that have a supported type."""
        with open(self.config_path, 'r') as f:
            databases = json.load(f).get('databases', {})
        return [name for name, conn_config in databases.items()
                if str(conn_config.get('type') or name).lower() in self.CONNECTION_TYPES]
        
    def open_manual_cleanup(self):
        """
        Dialog that runs manual_cleanup.py for one connection (or all of them) and shows its
        output. It removes leftover test_user_* users, test roles and test tables, for example
        after "Force Stop" or a killed run.
        """
        if self.test_running:
            messagebox.showwarning("Warning", "A test is running. Stop it first: the cleanup would "
                                              "drop the objects of the running test.")
            return
        try:
            connections = self.get_cleanup_connections()
        except Exception as e:
            messagebox.showerror("Error", f"Cannot read the connections from {self.config_path}: {e}")
            return
        if not connections:
            messagebox.showwarning("Warning", "No database connection found in the configuration file. "
                                              "Add one and click Save Configuration first.")
            return
        
        all_label = "All connections"
        dialog = tk.Toplevel(self.root)
        dialog.title("Manual Cleanup")
        dialog.geometry("760x460")
        dialog.transient(self.root)
        dialog.grab_set()
        
        top = ttk.Frame(dialog, padding=10)
        top.pack(fill=tk.X)
        ttk.Label(top, text="Connection:").pack(side=tk.LEFT)
        choice = ttk.Combobox(top, width=30, state="readonly", values=[all_label] + connections)
        choice.current(1 if len(connections) == 1 else 0)
        choice.pack(side=tk.LEFT, padx=5)
        start_btn = ttk.Button(top, text="Start Cleanup")
        start_btn.pack(side=tk.LEFT, padx=5)
        close_btn = ttk.Button(top, text="Close", command=dialog.destroy)
        close_btn.pack(side=tk.RIGHT)
        
        ttk.Label(dialog, padding=(10, 0),
                  text="Drops the generated test_user_* users, test roles and test tables.\n"
                       "Connection settings are read from the saved configuration file.").pack(anchor=tk.W)
        output = scrolledtext.ScrolledText(dialog, height=18, state=tk.DISABLED, wrap=tk.WORD)
        output.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        lines = queue.Queue()
        running = {'value': False}
        
        def write(text):
            output.config(state=tk.NORMAL)
            output.insert(tk.END, text)
            output.see(tk.END)
            output.config(state=tk.DISABLED)
        
        def poll():
            """Show the output of the cleanup process (runs in the GUI thread)."""
            finished = False
            while True:
                try:
                    line = lines.get_nowait()
                except queue.Empty:
                    break
                if line is None:
                    finished = True
                else:
                    write(line)
            if finished:
                running['value'] = False
                start_btn.config(state=tk.NORMAL)
                close_btn.config(state=tk.NORMAL)
                choice.config(state="readonly")
                self.update_status("Manual cleanup finished")
            elif dialog.winfo_exists():
                dialog.after(100, poll)
        
        def work(targets):
            """Run manual_cleanup.py for every target connection (background thread)."""
            script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'manual_cleanup.py')
            try:
                for name in targets:
                    lines.put(f"===== {name} =====\n")
                    process = subprocess.Popen(
                        [sys.executable, '-u', script, '--config', os.path.abspath(self.config_path),
                         '--connection', name],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                        cwd=os.path.dirname(script))
                    for line in process.stdout:
                        lines.put(line)
                    code = process.wait()
                    lines.put(f"Finished {name}: " + ("OK" if code == 0 else f"FAILED (exit code {code})") + "\n\n")
            except Exception as e:
                lines.put(f"Error: {e}\n")
            finally:
                lines.put(None)
        
        def start():
            selected = choice.get()
            targets = connections if selected == all_label else [selected]
            if not messagebox.askyesno(
                    "Confirm",
                    f"Remove all generated test objects (test_user_*, test roles, test tables) from "
                    f"{selected.lower() if selected == all_label else repr(selected)}?",
                    parent=dialog):
                return
            running['value'] = True
            start_btn.config(state=tk.DISABLED)
            close_btn.config(state=tk.DISABLED)
            choice.config(state=tk.DISABLED)
            output.config(state=tk.NORMAL)
            output.delete('1.0', tk.END)
            output.config(state=tk.DISABLED)
            self.update_status("Manual cleanup running...")
            threading.Thread(target=work, args=(targets,), daemon=True).start()
            poll()
        
        start_btn.config(command=start)
        # The window cannot be closed while the cleanup is running
        dialog.protocol("WM_DELETE_WINDOW", lambda: None if running['value'] else dialog.destroy())
        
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
