"""
Main application for audio receiver (remote laptop).

This application receives audio over UDP and plays it through speakers,
optionally recording to a WAV file.
"""

import logging
import sys
import threading
import time
from datetime import datetime
from typing import Optional

from audio_utils import AudioPlayback, WAVWriter, calculate_audio_level
from network_utils import AudioReceiver
from ui_receiver import ReceiverUI
from virtual_mic_output import VirtualMicrophone, create_virtual_mic

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('receiver.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class ReceiverApp:
    """Main receiver application class."""
    
    def __init__(self):
        """Initialize receiver application."""
        self.audio_receiver: Optional[AudioReceiver] = None
        self.audio_playback: Optional[AudioPlayback] = None
        self.virtual_mic: Optional[VirtualMicrophone] = None
        self.wav_writer: Optional[WAVWriter] = None
        self.ui: Optional[ReceiverUI] = None
        self._stats_thread: Optional[threading.Thread] = None
        self._stats_running = False
        self.is_recording = False
        self.use_virtual_mic = False
    
    def _on_audio_data(self, audio_data: bytes):
        """
        Callback for received audio data.
        
        Args:
            audio_data: Raw audio bytes received over network
        """
        # Play audio through speakers or virtual mic
        if self.use_virtual_mic and self.virtual_mic:
            self.virtual_mic.write_audio(audio_data)
        elif self.audio_playback:
            self.audio_playback.play_audio(audio_data)
        
        # Write to WAV file if recording
        if self.is_recording and self.wav_writer:
            self.wav_writer.write(audio_data)
        
        # Update audio level meter
        if self.ui:
            level = calculate_audio_level(audio_data)
            self.ui.update_audio_level(level)
    
    def _start_receiving(self, port: int, record: bool, use_virtual_mic: bool = False) -> bool:
        """
        Start receiving audio.
        
        Args:
            port: UDP port to listen on
            record: Whether to record audio to WAV file
            use_virtual_mic: Whether to use virtual microphone instead of speakers
            
        Returns:
            True if started successfully, False otherwise
        """
        try:
            self.use_virtual_mic = use_virtual_mic
            
            if use_virtual_mic:
                # Try to create virtual microphone
                self.virtual_mic = create_virtual_mic(sample_rate=16000)
                if self.virtual_mic is None:
                    logger.error("Virtual microphone not available. Install VB-Cable or similar.")
                    return False
                
                if not self.virtual_mic.start():
                    logger.error("Failed to start virtual microphone")
                    return False
                
                logger.info("Using virtual microphone mode - Teams should detect this as a microphone")
            else:
                # Create audio playback to speakers
                self.audio_playback = AudioPlayback(
                    sample_rate=16000,
                    channels=1,
                    chunk_size=1024
                )
                
                if not self.audio_playback.start_playback():
                    logger.error("Failed to start audio playback")
                    return False
            
            # Create WAV writer if recording
            if record:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"recorded_audio_{timestamp}.wav"
                self.wav_writer = WAVWriter(
                    filename=filename,
                    sample_rate=16000,
                    channels=1,
                    sample_width=2
                )
                if not self.wav_writer.open():
                    logger.warning("Failed to open WAV file, continuing without recording")
                    self.wav_writer = None
                else:
                    self.is_recording = True
                    logger.info(f"Recording to: {filename}")
            
            # Create audio receiver
            self.audio_receiver = AudioReceiver(
                listen_port=port,
                jitter_buffer_ms=100,
                callback=self._on_audio_data
            )
            
            if not self.audio_receiver.start():
                logger.error("Failed to start audio receiver")
                self.audio_playback.stop_playback()
                if self.wav_writer:
                    self.wav_writer.close()
                    self.wav_writer = None
                return False
            
            # Start stats update thread
            self._stats_running = True
            self._stats_thread = threading.Thread(target=self._update_stats, daemon=True)
            self._stats_thread.start()
            
            logger.info(f"Started receiving on port {port}")
            return True
            
        except Exception as e:
            logger.error(f"Error starting receiving: {e}", exc_info=True)
            self._stop_receiving()
            return False
    
    def _stop_receiving(self):
        """Stop receiving audio."""
        logger.info("Stopping receiving...")
        
        self._stats_running = False
        
        if self.audio_receiver:
            self.audio_receiver.stop()
            self.audio_receiver = None
        
        if self.audio_playback:
            self.audio_playback.stop_playback()
            self.audio_playback = None
        
        if self.virtual_mic:
            self.virtual_mic.stop()
            self.virtual_mic = None
        
        if self.wav_writer:
            self.wav_writer.close()
            self.wav_writer = None
            self.is_recording = False
        
        if self._stats_thread and self._stats_thread.is_alive():
            self._stats_thread.join(timeout=1.0)
        
        logger.info("Receiving stopped")
    
    def _update_stats(self):
        """Update statistics in UI (runs in separate thread)."""
        while self._stats_running:
            try:
                if self.audio_receiver and self.ui:
                    stats = self.audio_receiver.get_stats()
                    stats_text = (
                        f"Received: {stats['packets_received']} | "
                        f"Lost: {stats['packets_lost']} | "
                        f"Buffer: {stats['buffer_size']}"
                    )
                    self.ui.update_stats(stats_text)
                time.sleep(1.0)
            except Exception as e:
                logger.error(f"Error updating stats: {e}")
                break
    
    def run(self):
        """Run the receiver application."""
        logger.info("Starting Voice Bridge Receiver Application")
        
        # Create UI
        self.ui = ReceiverUI(
            on_start=self._start_receiving,
            on_stop=self._stop_receiving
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
        self._stop_receiving()
        if self.ui:
            self.ui.close()
    
    def _cleanup(self):
        """Cleanup resources."""
        logger.info("Cleaning up...")
        self._stop_receiving()
        if self.ui:
            self.ui.close()


def main():
    """Main entry point."""
    app = ReceiverApp()
    app.run()


if __name__ == "__main__":
    main()

