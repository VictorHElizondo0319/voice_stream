"""
Tkinter UI for the audio receiver application.

Provides a simple interface for:
- Entering listen port
- Starting/stopping audio reception
- Enabling/disabling audio recording
- Displaying connection status
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class ReceiverUI:
    """Tkinter UI for audio receiver."""
    
    def __init__(
        self,
        on_start: Callable[[int, bool], bool],
        on_stop: Callable[[], None]
    ):
        """
        Initialize receiver UI.
        
        Args:
            on_start: Callback function called when Start is clicked (port, record) -> bool
            on_stop: Callback function called when Stop is clicked
        """
        self.on_start = on_start
        self.on_stop = on_stop
        self.is_receiving = False
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("Voice Bridge - Receiver")
        self.root.geometry("400x300")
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
            text="Audio Stream Receiver",
            font=("Arial", 16, "bold"),
            pady=10
        )
        title_label.pack()
        
        # Port input
        port_frame = tk.Frame(self.root, pady=10)
        port_frame.pack(fill=tk.X, padx=20)
        
        tk.Label(port_frame, text="Listen Port:", width=15, anchor='w').pack(side=tk.LEFT)
        self.port_entry = tk.Entry(port_frame, width=20)
        self.port_entry.pack(side=tk.LEFT, padx=5)
        self.port_entry.insert(0, "5000")  # Default port
        
        # Record checkbox
        record_frame = tk.Frame(self.root, pady=10)
        record_frame.pack(fill=tk.X, padx=20)
        
        self.record_var = tk.BooleanVar()
        self.record_checkbox = tk.Checkbutton(
            record_frame,
            text="Record incoming audio to WAV file",
            variable=self.record_var,
            font=("Arial", 10)
        )
        self.record_checkbox.pack(anchor='w')
        
        # Buttons frame
        button_frame = tk.Frame(self.root, pady=20)
        button_frame.pack()
        
        self.start_button = tk.Button(
            button_frame,
            text="Start Receiving",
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
        
        # Info label
        info_label = tk.Label(
            self.root,
            text="Note: Audio will play through speakers.\nTeams will pick up the audio via microphone.",
            font=("Arial", 8),
            fg="blue",
            justify=tk.LEFT,
            pady=5
        )
        info_label.pack()
    
    def _on_start_clicked(self):
        """Handle Start button click."""
        port_str = self.port_entry.get().strip()
        record = self.record_var.get()
        
        # Validate port
        try:
            port = int(port_str)
            if port < 1 or port > 65535:
                raise ValueError("Port out of range")
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid port number (1-65535)")
            return
        
        # Call callback
        success = self.on_start(port, record)
        
        if success:
            self.is_receiving = True
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            self.port_entry.config(state=tk.DISABLED)
            self.record_checkbox.config(state=tk.DISABLED)
            self.update_status("Status: Receiving...", "green")
        else:
            messagebox.showerror("Error", "Failed to start receiving. Check logs for details.")
    
    def _on_stop_clicked(self):
        """Handle Stop button click."""
        self.on_stop()
        self.is_receiving = False
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.port_entry.config(state=tk.NORMAL)
        self.record_checkbox.config(state=tk.NORMAL)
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
        if self.is_receiving:
            self._on_stop_clicked()
        self.root.quit()
        self.root.destroy()

