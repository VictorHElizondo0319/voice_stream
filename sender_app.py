"""
Main application for audio sender (local laptop).

This application captures audio from the local microphone and streams it
over UDP to a remote laptop.
"""

import logging
import sys
import threading
import time
from typing import Optional

from audio_utils import MicrophoneCapture, calculate_audio_level
from network_utils import AudioSender
from ui_sender import SenderUI

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sender.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class SenderApp:
    """Main sender application class."""
    
    def __init__(self):
        """Initialize sender application."""
        self.mic_capture: Optional[MicrophoneCapture] = None
        self.audio_sender: Optional[AudioSender] = None
        self.ui: Optional[SenderUI] = None
        self._stats_thread: Optional[threading.Thread] = None
        self._stats_running = False
    
    def _on_audio_data(self, audio_data: bytes):
        """
        Callback for captured audio data.
        
        Args:
            audio_data: Raw audio bytes from microphone
        """
        if self.audio_sender:
            self.audio_sender.send_audio(audio_data)
        
        # Update audio level meter
        if self.ui:
            level = calculate_audio_level(audio_data)
            self.ui.update_audio_level(level)
    
    def _start_streaming(self, ip: str, port: int, mic_device_index: Optional[int] = None) -> bool:
        """
        Start audio streaming.
        
        Args:
            ip: Remote IP address
            port: Remote UDP port
            mic_device_index: Optional microphone device index. None = default device.
            
        Returns:
            True if started successfully, False otherwise
        """
        try:
            # Create audio sender
            self.audio_sender = AudioSender(ip, port)
            if not self.audio_sender.connect():
                logger.error("Failed to create audio sender")
                return False
            
            # Create microphone capture with selected device
            self.mic_capture = MicrophoneCapture(
                sample_rate=16000,
                channels=1,
                chunk_size=1024,
                input_device_index=mic_device_index
            )
            
            # Start sender
            if not self.audio_sender.start():
                logger.error("Failed to start audio sender")
                return False
            
            # Start microphone capture
            if not self.mic_capture.start_capture(self._on_audio_data):
                logger.error("Failed to start microphone capture")
                self.audio_sender.stop()
                return False
            
            # Start stats update thread
            self._stats_running = True
            self._stats_thread = threading.Thread(target=self._update_stats, daemon=True)
            self._stats_thread.start()
            
            logger.info(f"Started streaming to {ip}:{port}")
            return True
            
        except Exception as e:
            logger.error(f"Error starting streaming: {e}", exc_info=True)
            self._stop_streaming()
            return False
    
    def _stop_streaming(self):
        """Stop audio streaming."""
        logger.info("Stopping streaming...")
        
        self._stats_running = False
        
        if self.mic_capture:
            self.mic_capture.stop_capture()
            self.mic_capture = None
        
        if self.audio_sender:
            self.audio_sender.stop()
            self.audio_sender = None
        
        if self._stats_thread and self._stats_thread.is_alive():
            self._stats_thread.join(timeout=1.0)
        
        logger.info("Streaming stopped")
    
    def _update_stats(self):
        """Update statistics in UI (runs in separate thread)."""
        while self._stats_running:
            try:
                if self.audio_sender and self.ui:
                    stats = self.audio_sender.get_stats()
                    stats_text = f"Sent: {stats['packets_sent']} | Dropped: {stats['packets_dropped']}"
                    self.ui.update_stats(stats_text)
                time.sleep(1.0)
            except Exception as e:
                logger.error(f"Error updating stats: {e}")
                break
    
    def run(self):
        """Run the sender application."""
        logger.info("Starting Voice Bridge Sender Application")
        
        # Create UI
        self.ui = SenderUI(
            on_start=self._start_streaming,
            on_stop=self._stop_streaming
        )
        
        # Handle window close
        self.ui.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # Run UI
        try:
            self.ui.run()
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
        finally:
            self._cleanup()
    
    def _on_closing(self):
        """Handle window close event."""
        self._stop_streaming()
        if self.ui:
            self.ui.close()
    
    def _cleanup(self):
        """Cleanup resources."""
        logger.info("Cleaning up...")
        self._stop_streaming()
        if self.ui:
            self.ui.close()


def main():
    """Main entry point."""
    app = SenderApp()
    app.run()


if __name__ == "__main__":
    main()

