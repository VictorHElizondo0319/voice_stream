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
import socket
from typing import Optional, Callable

logger = logging.getLogger(__name__)


def get_public_ip() -> str:
    """
    Get the public/internet IP address of this machine.
    
    Returns:
        Public IP address as string, or "Unknown" if not found
    """
    import urllib.request
    import urllib.error
    
    # Try multiple services in case one is down
    services = [
        "https://api.ipify.org",
        "https://icanhazip.com",
        "https://ifconfig.me/ip",
        "https://checkip.amazonaws.com"
    ]
    
    for service in services:
        try:
            with urllib.request.urlopen(service, timeout=3) as response:
                ip = response.read().decode('utf-8').strip()
                if ip and len(ip.split('.')) == 4:  # Basic IPv4 validation
                    return ip
        except Exception as e:
            logger.debug(f"Failed to get IP from {service}: {e}")
            continue
    
    # Fallback: try local IP if public IP fetch fails
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return f"{ip} (Local)"
    except:
        return "Unknown"


class ReceiverUI:
    """Tkinter UI for audio receiver."""
    
    def __init__(
        self,
        on_start: Callable[[int, bool, bool], bool],
        on_stop: Callable[[], None]
    ):
        """
        Initialize receiver UI.
        
        Args:
            on_start: Callback function called when Start is clicked (port, record, use_virtual_mic) -> bool
            on_stop: Callback function called when Stop is clicked
        """
        self.on_start = on_start
        self.on_stop = on_stop
        self.is_receiving = False
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("Voice Bridge - Receiver")
        self.root.geometry("400x420")
        self.root.resizable(False, False)
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Create and layout UI widgets."""
        # Public IP address display at top
        public_ip = get_public_ip()
        ip_frame_top = tk.Frame(self.root, bg="#E3F2FD", relief=tk.RAISED, borderwidth=1)
        ip_frame_top.pack(fill=tk.X, padx=5, pady=5)
        
        tk.Label(
            ip_frame_top,
            text=f"Your Internet IP Address: {public_ip}",
            font=("Arial", 10, "bold"),
            bg="#E3F2FD",
            fg="#1976D2",
            pady=5
        ).pack()
        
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
        
        # Output mode selection
        mode_frame = tk.Frame(self.root, pady=10)
        mode_frame.pack(fill=tk.X, padx=20)
        
        tk.Label(mode_frame, text="Output Mode:", width=15, anchor='w').pack(side=tk.LEFT)
        
        self.output_mode_var = tk.StringVar(value="speaker")
        speaker_radio = tk.Radiobutton(
            mode_frame,
            text="Speaker Output (Teams picks up via mic)",
            variable=self.output_mode_var,
            value="speaker",
            font=("Arial", 9)
        )
        speaker_radio.pack(anchor='w', padx=(0, 0))
        
        virtual_radio = tk.Radiobutton(
            mode_frame,
            text="Virtual Microphone (requires VB-Cable)",
            variable=self.output_mode_var,
            value="virtual",
            font=("Arial", 9)
        )
        virtual_radio.pack(anchor='w', padx=(0, 0))
        
        # Record checkbox
        record_frame = tk.Frame(self.root, pady=5)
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
        
        # Audio level meter frame
        level_frame = tk.Frame(self.root, pady=10)
        level_frame.pack()
        
        tk.Label(
            level_frame,
            text="Received Audio Level:",
            font=("Arial", 9),
            fg="gray"
        ).pack(anchor='w')
        
        # Create level meter (dots)
        self.level_meter_frame = tk.Frame(level_frame)
        self.level_meter_frame.pack(fill=tk.X, pady=5)
        
        self.level_dots = []
        num_dots = 20
        for i in range(num_dots):
            dot = tk.Label(
                self.level_meter_frame,
                text="●",
                font=("Arial", 8),
                fg="gray"
            )
            dot.pack(side=tk.LEFT, padx=1)
            self.level_dots.append(dot)
        
        self.current_level = 0.0
        
        # Info label
        self.info_label = tk.Label(
            self.root,
            text="",
            font=("Arial", 8),
            fg="blue",
            justify=tk.LEFT,
            pady=5
        )
        self.info_label.pack()
        
        # Update info based on mode
        self.output_mode_var.trace('w', self._on_mode_changed)
        self._on_mode_changed()
    
    def _on_mode_changed(self, *args):
        """Update info label when output mode changes."""
        mode = self.output_mode_var.get()
        if mode == "speaker":
            self.info_label.config(
                text="Note: Audio will play through speakers.\nTeams will pick up the audio via microphone."
            )
        else:
            self.info_label.config(
                text="Note: Requires VB-Cable or similar virtual audio device.\nTeams will detect it as a microphone input."
            )
    
    def _on_start_clicked(self):
        """Handle Start button click."""
        port_str = self.port_entry.get().strip()
        record = self.record_var.get()
        use_virtual_mic = (self.output_mode_var.get() == "virtual")
        
        # Validate port
        try:
            port = int(port_str)
            if port < 1 or port > 65535:
                raise ValueError("Port out of range")
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid port number (1-65535)")
            return
        
        # Call callback
        success = self.on_start(port, record, use_virtual_mic)
        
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
    
    def update_audio_level(self, level: float):
        """
        Update audio level meter (thread-safe).
        
        Args:
            level: Audio level between 0.0 and 1.0
        """
        # Use root.after to ensure UI updates happen on main thread
        self.root.after(0, self._update_audio_level_ui, level)
    
    def _update_audio_level_ui(self, level: float):
        """
        Internal method to update audio level meter UI (runs on main thread).
        
        Args:
            level: Audio level between 0.0 and 1.0
        """
        self.current_level = level
        num_active = int(level * len(self.level_dots))
        
        for i, dot in enumerate(self.level_dots):
            if i < num_active:
                # Color gradient: green -> yellow -> red
                if i < len(self.level_dots) * 0.6:
                    color = "#4CAF50"  # Green
                elif i < len(self.level_dots) * 0.85:
                    color = "#FFC107"  # Yellow/Orange
                else:
                    color = "#F44336"  # Red
                dot.config(fg=color)
            else:
                dot.config(fg="gray")
    
    def run(self):
        """Start the UI main loop."""
        self.root.mainloop()
    
    def close(self):
        """Close the UI window."""
        if self.is_receiving:
            self._on_stop_clicked()
        self.root.quit()
        self.root.destroy()

