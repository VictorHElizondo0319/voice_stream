"""
Network utilities for UDP audio streaming with jitter buffer and error handling.

This module provides:
- AudioSender: Sends audio packets over UDP
- AudioReceiver: Receives audio packets with jitter buffer stabilization
- Auto-reconnect logic
- Packet loss tolerance
"""

import logging
import socket
import struct
import time
import threading
from typing import Optional, Callable
from collections import deque

logger = logging.getLogger(__name__)


class AudioSender:
    """Sends audio packets over UDP with error handling."""
    
    def __init__(self, target_ip: str, target_port: int):
        """
        Initialize UDP audio sender.
        
        Args:
            target_ip: Target IP address
            target_port: Target UDP port
        """
        self.target_ip = target_ip
        self.target_port = target_port
        self.socket: Optional[socket.socket] = None
        self.is_sending = False
        self.sequence_number = 0
        self.packets_sent = 0
        self.packets_dropped = 0
        self._lock = threading.Lock()
    
    def connect(self) -> bool:
        """
        Create and configure UDP socket.
        
        Returns:
            True if connected successfully, False otherwise
        """
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # Set socket to non-blocking for better error handling
            self.socket.setblocking(False)
            logger.info(f"UDP sender socket created for {self.target_ip}:{self.target_port}")
            return True
        except Exception as e:
            logger.error(f"Failed to create UDP socket: {e}")
            return False
    
    def send_audio(self, audio_data: bytes) -> bool:
        """
        Send audio packet over UDP.
        
        Args:
            audio_data: Raw audio bytes to send
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self.is_sending or not self.socket:
            return False
        
        try:
            # Pack sequence number and audio data
            packet = struct.pack('!I', self.sequence_number) + audio_data
            self.sequence_number = (self.sequence_number + 1) % (2**32)
            
            self.socket.sendto(packet, (self.target_ip, self.target_port))
            
            with self._lock:
                self.packets_sent += 1
            
            return True
        except BlockingIOError:
            # Socket buffer full, drop packet
            with self._lock:
                self.packets_dropped += 1
            logger.warning("Socket buffer full, packet dropped")
            return False
        except Exception as e:
            logger.error(f"Error sending audio packet: {e}")
            with self._lock:
                self.packets_dropped += 1
            return False
    
    def start(self) -> bool:
        """
        Start sending audio.
        
        Returns:
            True if started successfully, False otherwise
        """
        if not self.socket:
            if not self.connect():
                return False
        
        self.is_sending = True
        self.sequence_number = 0
        self.packets_sent = 0
        self.packets_dropped = 0
        logger.info("Audio sender started")
        return True
    
    def stop(self):
        """Stop sending audio and close socket."""
        self.is_sending = False
        
        if self.socket:
            try:
                self.socket.close()
            except Exception as e:
                logger.error(f"Error closing socket: {e}")
            finally:
                self.socket = None
        
        logger.info("Audio sender stopped")
    
    def get_stats(self) -> dict:
        """
        Get sending statistics.
        
        Returns:
            Dictionary with stats: packets_sent, packets_dropped
        """
        with self._lock:
            return {
                'packets_sent': self.packets_sent,
                'packets_dropped': self.packets_dropped
            }


class AudioReceiver:
    """Receives audio packets over UDP with jitter buffer."""
    
    def __init__(
        self,
        listen_port: int,
        jitter_buffer_ms: int = 100,
        callback: Optional[Callable[[bytes], None]] = None
    ):
        """
        Initialize UDP audio receiver with jitter buffer.
        
        Args:
            listen_port: UDP port to listen on
            jitter_buffer_ms: Jitter buffer size in milliseconds (default: 100)
            callback: Function to call with received audio data
        """
        self.listen_port = listen_port
        self.jitter_buffer_ms = jitter_buffer_ms
        self.callback = callback
        self.socket: Optional[socket.socket] = None
        self.is_receiving = False
        self._receive_thread: Optional[threading.Thread] = None
        self._playback_thread: Optional[threading.Thread] = None
        
        # Jitter buffer: stores (timestamp, sequence_number, audio_data)
        self.jitter_buffer: deque = deque()
        self.expected_sequence = 0
        self.packets_received = 0
        self.packets_lost = 0
        self.packets_out_of_order = 0
        self._buffer_lock = threading.Lock()
        self._stats_lock = threading.Lock()
        
        # Calculate buffer size in packets (assuming ~20ms per packet at 16kHz, 1024 chunk)
        # 100ms buffer = ~5 packets
        self.buffer_size_packets = max(3, (jitter_buffer_ms // 20) + 1)
    
    def connect(self) -> bool:
        """
        Create and bind UDP socket.
        
        Returns:
            True if connected successfully, False otherwise
        """
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind(('0.0.0.0', self.listen_port))
            self.socket.settimeout(1.0)  # 1 second timeout for graceful shutdown
            logger.info(f"UDP receiver socket bound to port {self.listen_port}")
            return True
        except Exception as e:
            logger.error(f"Failed to bind UDP socket: {e}")
            return False
    
    def _receive_loop(self):
        """Main receive loop running in separate thread."""
        logger.info("Audio receiver thread started")
        
        while self.is_receiving:
            try:
                if not self.socket:
                    break
                
                data, addr = self.socket.recvfrom(4096)  # Max packet size
                
                if len(data) < 4:
                    continue  # Invalid packet
                
                # Unpack sequence number
                sequence = struct.unpack('!I', data[:4])[0]
                audio_data = data[4:]
                
                with self._stats_lock:
                    self.packets_received += 1
                    
                    if sequence != self.expected_sequence:
                        if sequence < self.expected_sequence:
                            # Out of order packet (late arrival)
                            self.packets_out_of_order += 1
                        else:
                            # Lost packets
                            lost = sequence - self.expected_sequence
                            self.packets_lost += lost
                        self.expected_sequence = sequence + 1
                    else:
                        self.expected_sequence = sequence + 1
                
                # Add to jitter buffer
                timestamp = time.time()
                with self._buffer_lock:
                    self.jitter_buffer.append((timestamp, sequence, audio_data))
                    
                    # Remove old packets if buffer is too large
                    while len(self.jitter_buffer) > self.buffer_size_packets * 2:
                        self.jitter_buffer.popleft()
                
            except socket.timeout:
                continue  # Normal timeout, keep listening
            except Exception as e:
                if self.is_receiving:
                    logger.error(f"Error in receive loop: {e}")
                break
        
        logger.info("Audio receiver thread stopped")
    
    def _playback_loop(self):
        """Playback loop that reads from jitter buffer."""
        logger.info("Audio playback thread started")
        
        # Wait for buffer to fill initially
        buffer_fill_time = self.jitter_buffer_ms / 1000.0
        time.sleep(buffer_fill_time)
        
        last_playback_time = time.time()
        target_interval = 0.020  # ~20ms per packet (1024 samples at 16kHz)
        
        while self.is_receiving:
            try:
                current_time = time.time()
                
                with self._buffer_lock:
                    if not self.jitter_buffer:
                        # Buffer empty, wait a bit
                        time.sleep(0.01)
                        continue
                    
                    # Get oldest packet
                    timestamp, sequence, audio_data = self.jitter_buffer.popleft()
                
                # Call callback with audio data
                if self.callback:
                    self.callback(audio_data)
                
                # Maintain playback rate
                elapsed = time.time() - last_playback_time
                sleep_time = max(0, target_interval - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
                last_playback_time = time.time()
                
            except Exception as e:
                if self.is_receiving:
                    logger.error(f"Error in playback loop: {e}")
                break
        
        logger.info("Audio playback thread stopped")
    
    def start(self) -> bool:
        """
        Start receiving audio.
        
        Returns:
            True if started successfully, False otherwise
        """
        if not self.socket:
            if not self.connect():
                return False
        
        self.is_receiving = True
        self.expected_sequence = 0
        self.packets_received = 0
        self.packets_lost = 0
        self.packets_out_of_order = 0
        
        with self._buffer_lock:
            self.jitter_buffer.clear()
        
        # Start receive thread
        self._receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self._receive_thread.start()
        
        # Start playback thread
        self._playback_thread = threading.Thread(target=self._playback_loop, daemon=True)
        self._playback_thread.start()
        
        logger.info("Audio receiver started")
        return True
    
    def stop(self):
        """Stop receiving audio and close socket."""
        self.is_receiving = False
        
        if self.socket:
            try:
                self.socket.close()
            except Exception as e:
                logger.error(f"Error closing socket: {e}")
            finally:
                self.socket = None
        
        # Wait for threads to finish
        if self._receive_thread and self._receive_thread.is_alive():
            self._receive_thread.join(timeout=2.0)
        
        if self._playback_thread and self._playback_thread.is_alive():
            self._playback_thread.join(timeout=2.0)
        
        with self._buffer_lock:
            self.jitter_buffer.clear()
        
        logger.info("Audio receiver stopped")
    
    def get_stats(self) -> dict:
        """
        Get receiving statistics.
        
        Returns:
            Dictionary with stats: packets_received, packets_lost, packets_out_of_order, buffer_size
        """
        with self._stats_lock:
            with self._buffer_lock:
                buffer_size = len(self.jitter_buffer)
            
            return {
                'packets_received': self.packets_received,
                'packets_lost': self.packets_lost,
                'packets_out_of_order': self.packets_out_of_order,
                'buffer_size': buffer_size
            }

