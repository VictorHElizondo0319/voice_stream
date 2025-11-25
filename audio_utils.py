"""
Audio utilities for microphone capture, playback, and WAV file writing.

This module provides classes for:
- Capturing audio from the microphone
- Playing audio through speakers
- Writing audio to WAV files
"""

import logging
import threading
import wave
from typing import Optional, Callable
import numpy as np

try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    logging.warning("PyAudio not available, falling back to sounddevice")

try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False
    logging.warning("sounddevice not available")

logger = logging.getLogger(__name__)


def calculate_audio_level(audio_data: bytes, sample_width: int = 2) -> float:
    """
    Calculate audio level (RMS) from raw audio bytes.
    
    Args:
        audio_data: Raw audio bytes (16-bit PCM)
        sample_width: Bytes per sample (default: 2 for 16-bit)
    
    Returns:
        Audio level as a float between 0.0 and 1.0
    """
    if not audio_data or len(audio_data) == 0:
        return 0.0
    
    try:
        # Convert bytes to numpy array
        if sample_width == 2:
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
        else:
            # For other sample widths, convert appropriately
            audio_array = np.frombuffer(audio_data, dtype=f'int{sample_width * 8}')
        
        # Calculate RMS (Root Mean Square) level
        if len(audio_array) == 0:
            return 0.0
        
        # Convert to float and calculate RMS
        audio_float = audio_array.astype(np.float32)
        rms = np.sqrt(np.mean(audio_float ** 2))
        
        # Normalize to 0-1 range (16-bit max is 32768)
        # Use a more sensitive scale - divide by max/2 for better visibility
        max_level = 16384.0  # Half of 32768 for better sensitivity
        level = min(rms / max_level, 1.0)
        
        # Apply a slight boost for better visibility of low levels
        # Use square root to make lower levels more visible
        level = np.sqrt(level)
        
        return float(level)
    except Exception as e:
        logger.debug(f"Error calculating audio level: {e}")
        return 0.0


def list_audio_devices() -> list:
    """
    List all available audio output devices.
    
    Returns:
        List of dictionaries with device info: {'index': int, 'name': str, 'channels': int}
    """
    devices = []
    
    if PYAUDIO_AVAILABLE:
        try:
            audio = pyaudio.PyAudio()
            device_count = audio.get_device_count()
            
            for i in range(device_count):
                try:
                    info = audio.get_device_info_by_index(i)
                    # Only include output devices
                    if info['maxOutputChannels'] > 0:
                        devices.append({
                            'index': i,
                            'name': info['name'],
                            'channels': info['maxOutputChannels'],
                            'default_sample_rate': int(info['defaultSampleRate'])
                        })
                except Exception as e:
                    logger.debug(f"Error getting device {i} info: {e}")
            
            audio.terminate()
        except Exception as e:
            logger.error(f"Error listing PyAudio devices: {e}")
    elif SOUNDDEVICE_AVAILABLE:
        try:
            device_list = sd.query_devices()
            for i, device in enumerate(device_list):
                if device['max_output_channels'] > 0:
                    devices.append({
                        'index': i,
                        'name': device['name'],
                        'channels': device['max_output_channels'],
                        'default_sample_rate': int(device['default_samplerate'])
                    })
        except Exception as e:
            logger.error(f"Error listing sounddevice devices: {e}")
    
    return devices


def list_input_devices() -> list:
    """
    List all available audio input devices (microphones).
    
    Returns:
        List of dictionaries with device info: {'index': int, 'name': str, 'channels': int, 'default_sample_rate': int}
    """
    devices = []
    
    if PYAUDIO_AVAILABLE:
        try:
            audio = pyaudio.PyAudio()
            device_count = audio.get_device_count()
            
            for i in range(device_count):
                try:
                    info = audio.get_device_info_by_index(i)
                    # Only include input devices
                    if info['maxInputChannels'] > 0:
                        devices.append({
                            'index': i,
                            'name': info['name'],
                            'channels': info['maxInputChannels'],
                            'default_sample_rate': int(info['defaultSampleRate'])
                        })
                except Exception as e:
                    logger.debug(f"Error getting device {i} info: {e}")
            
            audio.terminate()
        except Exception as e:
            logger.error(f"Error listing PyAudio input devices: {e}")
    elif SOUNDDEVICE_AVAILABLE:
        try:
            device_list = sd.query_devices()
            for i, device in enumerate(device_list):
                if device['max_input_channels'] > 0:
                    devices.append({
                        'index': i,
                        'name': device['name'],
                        'channels': device['max_input_channels'],
                        'default_sample_rate': int(device['default_samplerate'])
                    })
        except Exception as e:
            logger.error(f"Error listing sounddevice input devices: {e}")
    
    return devices


def find_virtual_audio_device(device_name_keywords: list = None) -> Optional[int]:
    """
    Find a virtual audio device (like VB-Cable) by name keywords.
    
    Args:
        device_name_keywords: List of keywords to search for in device name.
                             Default: ['cable', 'virtual', 'vb-audio', 'scream']
    
    Returns:
        Device index if found, None otherwise
    """
    if device_name_keywords is None:
        device_name_keywords = ['cable', 'virtual', 'vb-audio', 'scream', 'blackhole']
    
    devices = list_audio_devices()
    
    for device in devices:
        device_name_lower = device['name'].lower()
        for keyword in device_name_keywords:
            if keyword.lower() in device_name_lower:
                logger.info(f"Found virtual audio device: {device['name']} (index: {device['index']})")
                return device['index']
    
    logger.warning("No virtual audio device found. Install VB-Cable or similar virtual audio cable.")
    return None


class MicrophoneCapture:
    """Captures audio from the microphone in real-time."""
    
    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        chunk_size: int = 1024,
        format_width: int = 2,  # 16-bit = 2 bytes
        input_device_index: Optional[int] = None
    ):
        """
        Initialize microphone capture.
        
        Args:
            sample_rate: Sample rate in Hz (default: 16000)
            channels: Number of audio channels (default: 1 for mono)
            chunk_size: Number of frames per buffer (default: 1024)
            format_width: Bytes per sample (default: 2 for 16-bit)
            input_device_index: Optional PyAudio device index for specific input device.
                               None = default device.
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.format_width = format_width
        self.input_device_index = input_device_index
        self.is_recording = False
        self.audio_stream: Optional[object] = None
        self.audio = None
        self.callback: Optional[Callable] = None
        self._thread: Optional[threading.Thread] = None
        
        if PYAUDIO_AVAILABLE:
            self.audio = pyaudio.PyAudio()
            logger.info("Using PyAudio for microphone capture")
        elif SOUNDDEVICE_AVAILABLE:
            logger.info("Using sounddevice for microphone capture")
        else:
            raise RuntimeError("Neither PyAudio nor sounddevice is available")
    
    def start_capture(self, callback: Callable[[bytes], None]) -> bool:
        """
        Start capturing audio from microphone.
        
        Args:
            callback: Function to call with audio data (bytes)
            
        Returns:
            True if started successfully, False otherwise
        """
        if self.is_recording:
            logger.warning("Microphone capture already running")
            return False
        
        self.callback = callback
        self.is_recording = True
        
        if PYAUDIO_AVAILABLE:
            return self._start_pyaudio()
        else:
            return self._start_sounddevice()
    
    def _start_pyaudio(self) -> bool:
        """Start capture using PyAudio."""
        try:
            device_info = None
            if self.input_device_index is not None:
                try:
                    device_info = self.audio.get_device_info_by_index(self.input_device_index)
                    logger.info(f"Using input device: {device_info['name']}")
                except Exception as e:
                    logger.warning(f"Could not get device info for index {self.input_device_index}: {e}")
                    logger.info("Falling back to default input device")
                    self.input_device_index = None
            
            self.audio_stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=self.input_device_index,
                frames_per_buffer=self.chunk_size,
                stream_callback=self._pyaudio_callback
            )
            self.audio_stream.start_stream()
            device_name = device_info['name'] if device_info else "default"
            logger.info(f"Started microphone capture: {self.sample_rate}Hz, {self.channels}ch, chunk={self.chunk_size}, device={device_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to start microphone capture: {e}")
            self.is_recording = False
            return False
    
    def _pyaudio_callback(self, in_data, frame_count, time_info, status):
        """PyAudio stream callback."""
        if self.is_recording and self.callback:
            self.callback(in_data)
        return (None, pyaudio.paContinue)
    
    def _start_sounddevice(self) -> bool:
        """Start capture using sounddevice."""
        def capture_loop():
            try:
                device = self.input_device_index if self.input_device_index is not None else None
                if device is not None:
                    logger.info(f"Using sounddevice input device index: {device}")
                
                with sd.InputStream(
                    samplerate=self.sample_rate,
                    channels=self.channels,
                    blocksize=self.chunk_size,
                    dtype='int16',
                    device=device
                ) as stream:
                    while self.is_recording:
                        data, overflowed = stream.read(self.chunk_size)
                        if overflowed:
                            logger.warning("Audio buffer overflow")
                        if self.callback:
                            self.callback(data.tobytes())
            except Exception as e:
                logger.error(f"Error in sounddevice capture: {e}")
                self.is_recording = False
        
        self._thread = threading.Thread(target=capture_loop, daemon=True)
        self._thread.start()
        logger.info(f"Started microphone capture: {self.sample_rate}Hz, {self.channels}ch, chunk={self.chunk_size}")
        return True
    
    def stop_capture(self):
        """Stop capturing audio."""
        if not self.is_recording:
            return
        
        self.is_recording = False
        
        if PYAUDIO_AVAILABLE and self.audio_stream:
            try:
                self.audio_stream.stop_stream()
                self.audio_stream.close()
                self.audio_stream = None
                logger.info("Stopped microphone capture")
            except Exception as e:
                logger.error(f"Error stopping PyAudio stream: {e}")
        
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
    
    def __del__(self):
        """Cleanup on deletion."""
        self.stop_capture()
        if PYAUDIO_AVAILABLE and self.audio:
            try:
                self.audio.terminate()
            except:
                pass


class AudioPlayback:
    """Plays audio through speakers in real-time."""
    
    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        chunk_size: int = 1024,
        output_device_index: Optional[int] = None
    ):
        """
        Initialize audio playback.
        
        Args:
            sample_rate: Sample rate in Hz (default: 16000)
            channels: Number of audio channels (default: 1 for mono)
            chunk_size: Number of frames per buffer (default: 1024)
            output_device_index: Optional PyAudio device index for specific output device
                                (e.g., virtual audio cable). None = default device.
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.output_device_index = output_device_index
        self.is_playing = False
        self.audio_stream: Optional[object] = None
        self.audio = None
        self._thread: Optional[threading.Thread] = None
        self._audio_queue = []
        self._queue_lock = threading.Lock()
        
        if PYAUDIO_AVAILABLE:
            self.audio = pyaudio.PyAudio()
            logger.info("Using PyAudio for audio playback")
        elif SOUNDDEVICE_AVAILABLE:
            logger.info("Using sounddevice for audio playback")
        else:
            raise RuntimeError("Neither PyAudio nor sounddevice is available")
    
    def start_playback(self) -> bool:
        """
        Start audio playback stream.
        
        Returns:
            True if started successfully, False otherwise
        """
        if self.is_playing:
            logger.warning("Audio playback already running")
            return False
        
        self.is_playing = True
        
        if PYAUDIO_AVAILABLE:
            return self._start_pyaudio()
        else:
            return self._start_sounddevice()
    
    def _start_pyaudio(self) -> bool:
        """Start playback using PyAudio."""
        try:
            device_info = None
            if self.output_device_index is not None:
                try:
                    device_info = self.audio.get_device_info_by_index(self.output_device_index)
                    logger.info(f"Using output device: {device_info['name']}")
                except Exception as e:
                    logger.warning(f"Could not get device info for index {self.output_device_index}: {e}")
                    logger.info("Falling back to default output device")
                    self.output_device_index = None
            
            self.audio_stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                output=True,
                output_device_index=self.output_device_index,
                frames_per_buffer=self.chunk_size,
                stream_callback=self._pyaudio_callback
            )
            self.audio_stream.start_stream()
            device_name = device_info['name'] if device_info else "default"
            logger.info(f"Started audio playback: {self.sample_rate}Hz, {self.channels}ch, chunk={self.chunk_size}, device={device_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to start audio playback: {e}")
            self.is_playing = False
            return False
    
    def _pyaudio_callback(self, in_data, frame_count, time_info, status):
        """PyAudio stream callback for playback."""
        with self._queue_lock:
            if self._audio_queue:
                data = self._audio_queue.pop(0)
                return (data, pyaudio.paContinue)
            else:
                # Return silence if no data available
                silence = b'\x00' * (frame_count * self.channels * 2)
                return (silence, pyaudio.paContinue)
    
    def _start_sounddevice(self) -> bool:
        """Start playback using sounddevice."""
        def playback_loop():
            try:
                device = self.output_device_index if self.output_device_index is not None else None
                if device is not None:
                    logger.info(f"Using sounddevice output device index: {device}")
                
                with sd.OutputStream(
                    samplerate=self.sample_rate,
                    channels=self.channels,
                    blocksize=self.chunk_size,
                    dtype='int16',
                    device=device
                ) as stream:
                    while self.is_playing:
                        with self._queue_lock:
                            if self._audio_queue:
                                data = self._audio_queue.pop(0)
                            else:
                                data = None
                        
                        if data:
                            audio_array = np.frombuffer(data, dtype=np.int16)
                            audio_array = audio_array.reshape(-1, self.channels)
                            stream.write(audio_array)
                        else:
                            # Small sleep to avoid busy waiting
                            import time
                            time.sleep(0.01)
            except Exception as e:
                logger.error(f"Error in sounddevice playback: {e}")
                self.is_playing = False
        
        self._thread = threading.Thread(target=playback_loop, daemon=True)
        self._thread.start()
        logger.info(f"Started audio playback: {self.sample_rate}Hz, {self.channels}ch, chunk={self.chunk_size}")
        return True
    
    def play_audio(self, audio_data: bytes):
        """
        Queue audio data for playback.
        
        Args:
            audio_data: Raw audio bytes (16-bit PCM)
        """
        if not self.is_playing:
            return
        
        with self._queue_lock:
            # Limit queue size to prevent memory issues
            if len(self._audio_queue) < 10:
                self._audio_queue.append(audio_data)
            else:
                logger.warning("Audio queue full, dropping packet")
    
    def stop_playback(self):
        """Stop audio playback."""
        if not self.is_playing:
            return
        
        self.is_playing = False
        
        if PYAUDIO_AVAILABLE and self.audio_stream:
            try:
                self.audio_stream.stop_stream()
                self.audio_stream.close()
                self.audio_stream = None
                logger.info("Stopped audio playback")
            except Exception as e:
                logger.error(f"Error stopping PyAudio stream: {e}")
        
        with self._queue_lock:
            self._audio_queue.clear()
        
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
    
    def __del__(self):
        """Cleanup on deletion."""
        self.stop_playback()
        if PYAUDIO_AVAILABLE and self.audio:
            try:
                self.audio.terminate()
            except:
                pass


class WAVWriter:
    """Writes audio data to WAV files."""
    
    def __init__(
        self,
        filename: str,
        sample_rate: int = 16000,
        channels: int = 1,
        sample_width: int = 2  # 16-bit = 2 bytes
    ):
        """
        Initialize WAV file writer.
        
        Args:
            filename: Output WAV file path
            sample_rate: Sample rate in Hz (default: 16000)
            channels: Number of audio channels (default: 1 for mono)
            sample_width: Bytes per sample (default: 2 for 16-bit)
        """
        self.filename = filename
        self.sample_rate = sample_rate
        self.channels = channels
        self.sample_width = sample_width
        self.wav_file: Optional[wave.Wave_write] = None
        self.is_open = False
    
    def open(self) -> bool:
        """
        Open WAV file for writing.
        
        Returns:
            True if opened successfully, False otherwise
        """
        try:
            self.wav_file = wave.open(self.filename, 'wb')
            self.wav_file.setnchannels(self.channels)
            self.wav_file.setsampwidth(self.sample_width)
            self.wav_file.setframerate(self.sample_rate)
            self.is_open = True
            logger.info(f"Opened WAV file for writing: {self.filename}")
            return True
        except Exception as e:
            logger.error(f"Failed to open WAV file: {e}")
            return False
    
    def write(self, audio_data: bytes):
        """
        Write audio data to WAV file.
        
        Args:
            audio_data: Raw audio bytes (16-bit PCM)
        """
        if not self.is_open or not self.wav_file:
            return
        
        try:
            self.wav_file.writeframes(audio_data)
        except Exception as e:
            logger.error(f"Error writing to WAV file: {e}")
    
    def close(self):
        """Close WAV file."""
        if self.wav_file:
            try:
                self.wav_file.close()
                self.is_open = False
                logger.info(f"Closed WAV file: {self.filename}")
            except Exception as e:
                logger.error(f"Error closing WAV file: {e}")
            finally:
                self.wav_file = None
    
    def __enter__(self):
        """Context manager entry."""
        self.open()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

