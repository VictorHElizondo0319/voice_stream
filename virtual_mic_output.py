"""
Optional virtual microphone output module.

This module provides functionality to create a virtual audio device that
can be used as a microphone input in Microsoft Teams and other applications.

NOTE: This is a stub implementation. Full implementation requires:
- Windows: VB-Cable or Scream Virtual Audio Device
- Linux: PulseAudio virtual sink/source or JACK
- macOS: BlackHole or Soundflower

For Windows, you can use:
- VB-Cable (free): https://vb-audio.com/Cable/
- Scream Virtual Audio Device: https://github.com/duncanthrax/scream

This module provides a basic interface that can be extended.
"""

import logging
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class VirtualMicrophone:
    """
    Virtual microphone output class.
    
    This class creates a virtual audio device that can be used as a microphone
    input source in applications like Microsoft Teams.
    """
    
    def __init__(
        self,
        device_name: str = "Voice Bridge Virtual Mic",
        sample_rate: int = 16000,
        channels: int = 1
    ):
        """
        Initialize virtual microphone.
        
        Args:
            device_name: Name of the virtual device
            sample_rate: Sample rate in Hz (default: 16000)
            channels: Number of audio channels (default: 1 for mono)
        """
        self.device_name = device_name
        self.sample_rate = sample_rate
        self.channels = channels
        self.is_active = False
        self._audio_callback: Optional[Callable[[bytes], None]] = None
        
        logger.info(f"Virtual microphone initialized: {device_name}")
        logger.warning(
            "Virtual microphone is a stub. For full functionality, install:\n"
            "  Windows: VB-Cable (https://vb-audio.com/Cable/)\n"
            "  Linux: Configure PulseAudio virtual sink\n"
            "  macOS: BlackHole (https://github.com/ExistentialAudio/BlackHole)"
        )
    
    def start(self, audio_callback: Callable[[bytes], None]) -> bool:
        """
        Start virtual microphone output.
        
        Args:
            audio_callback: Function to provide audio data (bytes) -> None
            
        Returns:
            True if started successfully, False otherwise
        """
        if self.is_active:
            logger.warning("Virtual microphone already active")
            return False
        
        self._audio_callback = audio_callback
        
        # TODO: Implement actual virtual device creation
        # This would require platform-specific code:
        # - Windows: Use WASAPI loopback or VB-Cable
        # - Linux: Use PulseAudio virtual sink
        # - macOS: Use BlackHole
        
        logger.warning("Virtual microphone start() is not fully implemented")
        logger.info("Using speaker output mode instead (Mode 1)")
        logger.info("Teams will pick up audio from speakers via microphone")
        
        self.is_active = True
        return True
    
    def write_audio(self, audio_data: bytes):
        """
        Write audio data to virtual microphone.
        
        Args:
            audio_data: Raw audio bytes (16-bit PCM)
        """
        if not self.is_active:
            return
        
        # TODO: Write audio data to virtual device
        # This would send the audio to the virtual audio device
        
        logger.debug(f"Virtual mic received {len(audio_data)} bytes")
    
    def stop(self):
        """Stop virtual microphone output."""
        if not self.is_active:
            return
        
        self.is_active = False
        self._audio_callback = None
        logger.info("Virtual microphone stopped")
    
    @staticmethod
    def list_available_devices() -> list:
        """
        List available virtual audio devices.
        
        Returns:
            List of available device names
        """
        # TODO: Implement device enumeration
        # This would scan for available virtual audio devices
        
        logger.warning("Device enumeration not implemented")
        return []
    
    @staticmethod
    def is_virtual_device_available() -> bool:
        """
        Check if a virtual audio device is available.
        
        Returns:
            True if virtual device is available, False otherwise
        """
        # TODO: Check for VB-Cable, Scream, BlackHole, etc.
        
        logger.warning("Virtual device check not implemented")
        return False


def create_virtual_mic(
    device_name: str = "Voice Bridge Virtual Mic",
    sample_rate: int = 16000
) -> Optional[VirtualMicrophone]:
    """
    Factory function to create a virtual microphone.
    
    Args:
        device_name: Name of the virtual device
        sample_rate: Sample rate in Hz
        
    Returns:
        VirtualMicrophone instance or None if not available
    """
    if not VirtualMicrophone.is_virtual_device_available():
        logger.warning("Virtual audio device not available")
        return None
    
    return VirtualMicrophone(device_name, sample_rate)


# Example integration with receiver_app.py:
#
# In receiver_app.py, you could add:
#
# from virtual_mic_output import create_virtual_mic
#
# class ReceiverApp:
#     def __init__(self):
#         ...
#         self.virtual_mic = create_virtual_mic()
#
#     def _start_receiving(self, port: int, record: bool) -> bool:
#         ...
#         if self.virtual_mic:
#             self.virtual_mic.start(self._on_audio_data)
#         else:
#             # Fall back to speaker output
#             self.audio_playback = AudioPlayback(...)
#

