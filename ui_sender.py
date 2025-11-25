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
import socket
from typing import Optional, Callable, List, Dict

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


class SenderUI:
    """Tkinter UI for audio sender."""
    
    def __init__(self, on_start: Callable[[str, int, Optional[int]], bool], on_stop: Callable[[], None]):
        """
        Initialize sender UI.
        
        Args:
            on_start: Callback function called when Start is clicked (ip, port, mic_device_index) -> bool
            on_stop: Callback function called when Stop is clicked
        """
        self.on_start = on_start
        self.on_stop = on_stop
        self.is_streaming = False
        self.microphone_devices: List[Dict] = []
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("Voice Bridge - Sender")
        self.root.geometry("400x380")
        self.root.resizable(False, False)
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        
        self._create_widgets()
    
    def _load_microphones(self):
        """Load available microphones into the dropdown."""
        try:
            from audio_utils import list_input_devices
            self.microphone_devices = list_input_devices()
            
            if not self.microphone_devices:
                logger.warning("No microphones found")
                self.mic_combo['values'] = ["No microphones found"]
                self.mic_combo.set("No microphones found")
                self.mic_combo.config(state="disabled")
                return
            
            # Create display names for dropdown
            device_names = [f"{dev['name']}" for dev in self.microphone_devices]
            self.mic_combo['values'] = device_names
            
            # Set default to first device or "Default"
            if self.microphone_devices:
                # Try to find default device
                default_index = None
                try:
                    import pyaudio
                    audio = pyaudio.PyAudio()
                    default_info = audio.get_default_input_device_info()
                    default_index = default_info['index']
                    audio.terminate()
                except:
                    pass
                
                if default_index is not None:
                    for i, dev in enumerate(self.microphone_devices):
                        if dev['index'] == default_index:
                            self.mic_combo.current(i)
                            break
                    else:
                        self.mic_combo.current(0)
                else:
                    self.mic_combo.current(0)
        except Exception as e:
            logger.error(f"Error loading microphones: {e}")
            self.mic_combo['values'] = ["Error loading microphones"]
            self.mic_combo.set("Error loading microphones")
            self.mic_combo.config(state="disabled")
    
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
        
        # Microphone selection
        mic_frame = tk.Frame(self.root, pady=10)
        mic_frame.pack(fill=tk.X, padx=20)
        
        tk.Label(mic_frame, text="Microphone:", width=15, anchor='w').pack(side=tk.LEFT)
        self.mic_var = tk.StringVar()
        self.mic_combo = ttk.Combobox(
            mic_frame,
            textvariable=self.mic_var,
            width=25,
            state="readonly"
        )
        self.mic_combo.pack(side=tk.LEFT, padx=5)
        self._load_microphones()
        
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
        
        # Audio level meter frame
        level_frame = tk.Frame(self.root, pady=10)
        level_frame.pack()
        
        tk.Label(
            level_frame,
            text="Microphone Level:",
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
        
        # Get selected microphone device index
        mic_device_index = None
        selected_mic = self.mic_var.get()
        if selected_mic and selected_mic not in ["No microphones found", "Error loading microphones"]:
            for dev in self.microphone_devices:
                if dev['name'] == selected_mic:
                    mic_device_index = dev['index']
                    break
        
        # Call callback
        success = self.on_start(ip, port, mic_device_index)
        
        if success:
            self.is_streaming = True
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            self.ip_entry.config(state=tk.DISABLED)
            self.port_entry.config(state=tk.DISABLED)
            self.mic_combo.config(state="disabled")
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
        self.mic_combo.config(state="readonly")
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
        if self.is_streaming:
            self._on_stop_clicked()
        self.root.quit()
        self.root.destroy()

