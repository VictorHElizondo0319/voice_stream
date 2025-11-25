"""
Optional virtual microphone output module.

This module provides functionality to output audio to a virtual audio device
that can be used as a microphone input in Microsoft Teams and other applications.

REQUIREMENTS:
- Windows: Install VB-Cable (free): https://vb-audio.com/Cable/
- Linux: Configure PulseAudio virtual sink
- macOS: Install BlackHole: https://github.com/ExistentialAudio/BlackHole

This module uses PyAudio or sounddevice to output to the virtual device.
"""

import logging
from typing import Optional, Callable
from audio_utils import AudioPlayback, find_virtual_audio_device, list_audio_devices

logger = logging.getLogger(__name__)


class VirtualMicrophone:
    """
    Virtual microphone output class.
    
    This class outputs audio to a virtual audio device (like VB-Cable) that can be
    used as a microphone input source in applications like Microsoft Teams.
    """
    
    def __init__(
        self,
        device_index: Optional[int] = None,
        device_name_keywords: Optional[list] = None,
        sample_rate: int = 16000,
        channels: int = 1,
        chunk_size: int = 1024
    ):
        """
        Initialize virtual microphone.
        
        Args:
            device_index: Optional PyAudio device index. If None, will auto-detect.
            device_name_keywords: Keywords to search for virtual device (if device_index is None)
            sample_rate: Sample rate in Hz (default: 16000)
            channels: Number of audio channels (default: 1 for mono)
            chunk_size: Number of frames per buffer (default: 1024)
        """
        self.device_index = device_index
        self.device_name_keywords = device_name_keywords
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.is_active = False
        self.audio_playback: Optional[AudioPlayback] = None
        self.device_name: Optional[str] = None
        
        # Auto-detect virtual device if not specified
        if self.device_index is None:
            self.device_index = find_virtual_audio_device(device_name_keywords)
            if self.device_index is not None:
                devices = list_audio_devices()
                for dev in devices:
                    if dev['index'] == self.device_index:
                        self.device_name = dev['name']
                        break
        
        if self.device_index is not None:
            logger.info(f"Virtual microphone initialized: {self.device_name or 'device index ' + str(self.device_index)}")
        else:
            logger.warning(
                "No virtual audio device found. Install:\n"
                "  Windows: VB-Cable (https://vb-audio.com/Cable/)\n"
                "  Linux: Configure PulseAudio virtual sink\n"
                "  macOS: BlackHole (https://github.com/ExistentialAudio/BlackHole)"
            )
    
    def start(self) -> bool:
        """
        Start virtual microphone output.
        
        Returns:
            True if started successfully, False otherwise
        """
        if self.is_active:
            logger.warning("Virtual microphone already active")
            return False
        
        if self.device_index is None:
            logger.error("No virtual audio device available. Cannot start virtual microphone.")
            return False
        
        try:
            # Create audio playback to the virtual device
            self.audio_playback = AudioPlayback(
                sample_rate=self.sample_rate,
                channels=self.channels,
                chunk_size=self.chunk_size,
                output_device_index=self.device_index
            )
            
            if not self.audio_playback.start_playback():
                logger.error("Failed to start audio playback to virtual device")
                return False
            
            self.is_active = True
            logger.info(f"Virtual microphone started on device: {self.device_name or 'index ' + str(self.device_index)}")
            logger.info("Teams should now detect this as a microphone input")
            return True
            
        except Exception as e:
            logger.error(f"Error starting virtual microphone: {e}")
            return False
    
    def write_audio(self, audio_data: bytes):
        """
        Write audio data to virtual microphone.
        
        Args:
            audio_data: Raw audio bytes (16-bit PCM)
        """
        if not self.is_active or not self.audio_playback:
            return
        
        self.audio_playback.play_audio(audio_data)
    
    def stop(self):
        """Stop virtual microphone output."""
        if not self.is_active:
            return
        
        if self.audio_playback:
            self.audio_playback.stop_playback()
            self.audio_playback = None
        
        self.is_active = False
        logger.info("Virtual microphone stopped")
    
    @staticmethod
    def list_available_devices() -> list:
        """
        List available virtual audio devices.
        
        Returns:
            List of dictionaries with device info
        """
        all_devices = list_audio_devices()
        virtual_keywords = ['cable', 'virtual', 'vb-audio', 'scream', 'blackhole']
        virtual_devices = []
        
        for device in all_devices:
            device_name_lower = device['name'].lower()
            for keyword in virtual_keywords:
                if keyword.lower() in device_name_lower:
                    virtual_devices.append(device)
                    break
        
        return virtual_devices
    
    @staticmethod
    def is_virtual_device_available() -> bool:
        """
        Check if a virtual audio device is available.
        
        Returns:
            True if virtual device is available, False otherwise
        """
        return find_virtual_audio_device() is not None


def create_virtual_mic(
    device_index: Optional[int] = None,
    sample_rate: int = 16000
) -> Optional[VirtualMicrophone]:
    """
    Factory function to create a virtual microphone.
    
    Args:
        device_index: Optional device index. If None, will auto-detect.
        sample_rate: Sample rate in Hz
    
    Returns:
        VirtualMicrophone instance or None if not available
    """
    vm = VirtualMicrophone(device_index=device_index, sample_rate=sample_rate)
    if vm.device_index is None:
        return None
    return vm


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

