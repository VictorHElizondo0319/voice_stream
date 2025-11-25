"""
Tkinter UI for the audio sender application.

Provides a simple interface for:
- Entering remote IP and port
- Starting/stopping audio streaming
- Displaying connection status
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class SenderUI:
    """Tkinter UI for audio sender."""
    
    def __init__(self, on_start: Callable[[str, int], bool], on_stop: Callable[[], None]):
        """
        Initialize sender UI.
        
        Args:
            on_start: Callback function called when Start is clicked (ip, port) -> bool
            on_stop: Callback function called when Stop is clicked
        """
        self.on_start = on_start
        self.on_stop = on_stop
        self.is_streaming = False
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("Voice Bridge - Sender")
        self.root.geometry("400x250")
        self.root.resizable(False, False)
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Create and layout UI widgets."""
        # Title
        title_label = tk.Label(
            self.root,
            text="Audio Stream Sender",
            font=("Arial", 16, "bold"),
            pady=10
        )
        title_label.pack()
        
        # IP Address input
        ip_frame = tk.Frame(self.root, pady=10)
        ip_frame.pack(fill=tk.X, padx=20)
        
        tk.Label(ip_frame, text="Remote IP Address:", width=15, anchor='w').pack(side=tk.LEFT)
        self.ip_entry = tk.Entry(ip_frame, width=20)
        self.ip_entry.pack(side=tk.LEFT, padx=5)
        self.ip_entry.insert(0, "192.168.1.100")  # Default IP
        
        # Port input
        port_frame = tk.Frame(self.root, pady=5)
        port_frame.pack(fill=tk.X, padx=20)
        
        tk.Label(port_frame, text="Port:", width=15, anchor='w').pack(side=tk.LEFT)
        self.port_entry = tk.Entry(port_frame, width=20)
        self.port_entry.pack(side=tk.LEFT, padx=5)
        self.port_entry.insert(0, "5000")  # Default port
        
        # Buttons frame
        button_frame = tk.Frame(self.root, pady=20)
        button_frame.pack()
        
        self.start_button = tk.Button(
            button_frame,
            text="Start Streaming",
            command=self._on_start_clicked,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 12, "bold"),
            width=15,
            height=2
        )
        self.start_button.pack(side=tk.LEFT, padx=10)
        
        self.stop_button = tk.Button(
            button_frame,
            text="Stop",
            command=self._on_stop_clicked,
            bg="#f44336",
            fg="white",
            font=("Arial", 12, "bold"),
            width=15,
            height=2,
            state=tk.DISABLED
        )
        self.stop_button.pack(side=tk.LEFT, padx=10)
        
        # Status label
        self.status_label = tk.Label(
            self.root,
            text="Status: Stopped",
            font=("Arial", 10),
            fg="gray",
            pady=10
        )
        self.status_label.pack()
        
        # Stats label
        self.stats_label = tk.Label(
            self.root,
            text="",
            font=("Arial", 9),
            fg="darkgray"
        )
        self.stats_label.pack()
    
    def _on_start_clicked(self):
        """Handle Start button click."""
        ip = self.ip_entry.get().strip()
        port_str = self.port_entry.get().strip()
        
        # Validate inputs
        if not ip:
            messagebox.showerror("Error", "Please enter a remote IP address")
            return
        
        try:
            port = int(port_str)
            if port < 1 or port > 65535:
                raise ValueError("Port out of range")
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid port number (1-65535)")
            return
        
        # Call callback
        success = self.on_start(ip, port)
        
        if success:
            self.is_streaming = True
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            self.ip_entry.config(state=tk.DISABLED)
            self.port_entry.config(state=tk.DISABLED)
            self.update_status("Status: Streaming...", "green")
        else:
            messagebox.showerror("Error", "Failed to start streaming. Check logs for details.")
    
    def _on_stop_clicked(self):
        """Handle Stop button click."""
        self.on_stop()
        self.is_streaming = False
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.ip_entry.config(state=tk.NORMAL)
        self.port_entry.config(state=tk.NORMAL)
        self.update_status("Status: Stopped", "gray")
        self.update_stats("")
    
    def update_status(self, text: str, color: str = "black"):
        """
        Update status label.
        
        Args:
            text: Status text
            color: Text color
        """
        self.status_label.config(text=text, fg=color)
    
    def update_stats(self, text: str):
        """
        Update statistics label.
        
        Args:
            text: Statistics text
        """
        self.stats_label.config(text=text)
    
    def run(self):
        """Start the UI main loop."""
        self.root.mainloop()
    
    def close(self):
        """Close the UI window."""
        if self.is_streaming:
            self._on_stop_clicked()
        self.root.quit()
        self.root.destroy()

