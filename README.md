# Voice Bridge - Local-to-Remote Microphone Streaming

A Python application that streams live microphone audio from your local laptop to a remote laptop over LAN/WAN, enabling the remote laptop to use your local microphone in Microsoft Teams meetings.

## 🎯 Use Case

When you join a Teams meeting on a remote machine (RDP/Citrix/remote laptop) that cannot access your local microphone, this application streams your local mic audio over the network so the remote machine can use it.

## 📋 Features

- **Real-time Audio Streaming**: Low-latency UDP streaming with jitter buffer
- **Two Applications**: Separate sender (local) and receiver (remote) apps
- **Simple UI**: Tkinter-based graphical interface
- **Audio Recording**: Optional WAV file recording on receiver
- **Packet Loss Tolerance**: Handles network issues gracefully
- **Auto-reconnect**: Automatic reconnection logic
- **Statistics**: Real-time packet statistics

## 🔧 Requirements

- Python 3.7 or higher
- Windows, Linux, or macOS
- Microphone (for sender)
- Speakers/Headphones (for receiver)
- Network connection between local and remote machines

## 📦 Installation

### 1. Clone or Download the Project

```bash
cd voice_stream
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note for Windows users**: PyAudio may require additional setup:
- Download the appropriate wheel from [here](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio)
- Install with: `pip install PyAudio-0.2.14-cpXX-cpXX-win_amd64.whl` (replace XX with your Python version)

**Alternative for easier installation**:
```bash
pip install sounddevice numpy
```

The application will automatically use `sounddevice` if PyAudio is not available.

### 3. Verify Installation

```bash
python sender_app.py
```

If the UI window opens, installation is successful.

## 🚀 Usage

### Local Machine (Sender)

1. Run the sender application:
   ```bash
   python sender_app.py
   ```

2. Enter the **remote laptop's IP address** in the UI
3. Enter the **port** (default: 5000)
4. Click **"Start Streaming"**
5. The status will show "Streaming..." when active

### Remote Machine (Receiver)

1. Run the receiver application:
   ```bash
   python receiver_app.py
   ```

2. Enter the **listen port** (must match sender's port, default: 5000)
3. Optionally check **"Record incoming audio to WAV file"** to save recordings
4. Click **"Start Receiving"**
5. Audio will play through speakers/headphones

### Using with Microsoft Teams

#### Mode 1: Speaker Output (Default - Recommended)

1. Start the receiver on the remote machine
2. Join your Teams meeting on the remote machine
3. In Teams settings, set your microphone to the **remote machine's built-in microphone**
4. Position the remote machine's microphone near the speakers
5. The remote microphone will pick up the audio playing from speakers (loop-air method)

**Tips for best quality**:
- Use headphones on the remote machine and position the mic close to one earpiece
- Reduce speaker volume to minimize feedback
- Use a directional microphone if available

#### Mode 2: Virtual Microphone (Advanced - Optional)

For direct microphone input to Teams without using speakers:

1. Install a virtual audio device:
   - **Windows**: [VB-Cable](https://vb-audio.com/Cable/) (free)
   - **Linux**: Configure PulseAudio virtual sink
   - **macOS**: [BlackHole](https://github.com/ExistentialAudio/BlackHole)

2. Modify `receiver_app.py` to use `virtual_mic_output.py` (see code comments)

3. Select the virtual device as microphone in Teams

**Note**: Virtual microphone support is currently a stub. Full implementation requires platform-specific code.

## 🌐 Network Configuration

### LAN Usage (Same Network)

1. Find the remote machine's local IP:
   - **Windows**: `ipconfig` (look for IPv4 Address)
   - **Linux/macOS**: `ifconfig` or `ip addr`

2. Enter this IP in the sender application
3. Ensure both machines are on the same network
4. No port forwarding needed

### WAN Usage (Different Networks)

For streaming over the internet:

1. **On the remote machine (receiver)**:
   - Find your public IP: visit [whatismyip.com](https://whatismyip.com)
   - Configure port forwarding on your router:
     - External Port: 5000 (or your chosen port)
     - Internal IP: Remote machine's local IP
     - Internal Port: 5000
     - Protocol: UDP

2. **On the local machine (sender)**:
   - Enter the remote machine's **public IP** address
   - Enter the forwarded port (default: 5000)

3. **Firewall Configuration**:
   - Ensure UDP port 5000 is open on both machines
   - Windows Firewall: Allow Python through firewall
   - Router firewall: Allow UDP port 5000

### Finding IP Addresses

**Local IP (LAN)**:
- Windows: `ipconfig`
- Linux/macOS: `ifconfig` or `ip addr show`

**Public IP (WAN)**:
- Visit [whatismyip.com](https://whatismyip.com) from the remote machine

## 📁 Project Structure

```
voice_stream/
├── sender_app.py          # Main sender application
├── receiver_app.py        # Main receiver application
├── audio_utils.py         # Audio capture, playback, WAV writing
├── network_utils.py       # UDP sender/receiver with jitter buffer
├── ui_sender.py           # Sender UI (Tkinter)
├── ui_receiver.py         # Receiver UI (Tkinter)
├── virtual_mic_output.py  # Virtual microphone stub (optional)
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## ⚙️ Configuration

### Audio Settings

Default audio settings (can be modified in code):
- **Sample Rate**: 16000 Hz
- **Channels**: 1 (mono)
- **Chunk Size**: 1024 frames
- **Format**: 16-bit PCM

### Network Settings

- **Protocol**: UDP (for low latency)
- **Jitter Buffer**: 100ms (configurable in `network_utils.py`)
- **Packet Size**: ~2048 bytes (1024 samples × 2 bytes)

## 🐛 Troubleshooting

### "Failed to start microphone capture"

- Check microphone permissions
- Ensure microphone is not in use by another application
- Try running as administrator (Windows)

### "Failed to bind UDP socket"

- Port may be in use by another application
- Try a different port number
- Check firewall settings

### No audio on receiver

- Verify network connectivity (ping the remote IP)
- Check that port is open and not blocked by firewall
- Ensure sender is actually streaming (check status)
- Verify audio output device is working

### High latency

- Reduce jitter buffer size in `network_utils.py` (lower `jitter_buffer_ms`)
- Check network latency: `ping <remote_ip>`
- Ensure both machines are on fast network (prefer wired over WiFi)

### Packet loss

- Check network stability
- Reduce network congestion
- Increase jitter buffer size for better tolerance
- Use wired connection instead of WiFi

### Teams not picking up audio

- Increase speaker volume (but watch for feedback)
- Position microphone closer to speakers
- Use headphones and position mic near earpiece
- Check Teams microphone settings and levels

## 📊 Statistics

Both applications display real-time statistics:

**Sender**:
- Packets sent
- Packets dropped

**Receiver**:
- Packets received
- Packets lost
- Out-of-order packets
- Jitter buffer size

## 🔒 Security Notes

- This application streams audio over UDP without encryption
- Only use on trusted networks or with VPN
- Do not use for sensitive conversations on public networks
- Consider adding encryption for production use

## 📝 Logging

Logs are saved to:
- `sender.log` - Sender application logs
- `receiver.log` - Receiver application logs

Logs include connection status, errors, and statistics.

## 🛠️ Development

### Code Structure

- **Type hints**: All functions include type annotations
- **Docstrings**: Comprehensive documentation
- **Logging**: Detailed logging throughout
- **Error handling**: Graceful error handling and recovery

### Extending the Application

- **Virtual Microphone**: See `virtual_mic_output.py` for integration guide
- **Encryption**: Add encryption layer in `network_utils.py`
- **Multiple Streams**: Extend to support multiple concurrent streams
- **Web UI**: Replace Tkinter with web-based interface

## 📄 License

This project is provided as-is for personal use.

## 🤝 Contributing

Feel free to submit issues, fork the repository, and create pull requests for improvements.

## ⚠️ Disclaimer

This software is provided "as-is" without warranty. Use at your own risk. Ensure compliance with your organization's IT policies when using on corporate networks.

## 📞 Support

For issues or questions:
1. Check the troubleshooting section
2. Review log files (`sender.log`, `receiver.log`)
3. Verify network connectivity and firewall settings
4. Check that all dependencies are installed correctly

---

**Happy Streaming! 🎤**

