# 🖐️ Sign Language Interpreter Bot

## 📘 Description

The **Sign Language Interpreter Bot** is a Python application that uses **computer vision** to detect and recognize hand gestures captured through a webcam, then translates them into **text and speech**. This project aims to **bridge the communication gap** between people who use sign language and those who do not.

The system leverages **OpenCV** for image processing, **MediaPipe** for real-time hand tracking and gesture recognition, and **Google Text-to-Speech (gTTS)** with **Pygame** for high-quality audio output.

## 🚀 Features

- Real-time hand tracking using webcam
- Gesture-to-text and text-to-speech translation
- Improved gesture detection sensitivity
- Enhanced audio feedback with Google TTS
- Visual stability indicator for gesture recognition
- Two versions: Command-line interface and Modern GUI
- Cross-platform compatibility

## 🧠 Technologies Used

| Library | Purpose |
|----------|----------|
| `OpenCV` | Captures and processes video frames |
| `MediaPipe` | Tracks hands and identifies hand landmarks |
| `gTTS` | Google Text-to-Speech for natural voice output |
| `Pygame` | Audio playback |
| `customtkinter` | Modern GUI interface |
| `Python 3.x` | Programming language used |

## 📦 Requirements

```
opencv-python
mediapipe
pyttsx3
pywin32
gTTS
pygame
customtkinter
pillow
```

## 📚 Supported Gestures

| Gesture | Symbol | Description |
|---------|--------|-------------|
| Hello | 👋 | Raise your hand with all fingers extended |
| Good | 👍 | Thumbs up |
| Bad | 👎 | Thumbs down |
| Victory | ✌️ | Index and middle fingers extended (peace sign) |
| OK | 👌 | Thumb and index finger touching to form a circle |
| Love | ❤️ | Heart shape with fingers |

## 📁 Project Structure

```
sign-language-interpreter-bot/
├── Documentation         # Project documentation
│   └── Presentation.pptx          # Main documentation page
├── Media                 # Project media files
│   ├── audio/            # Audio files used in the project
│   ├── images/           # Images used in the project
│   └── ...               # Other media files
├── Programming           # Project source code
│   ├── test/             # Test scripts
│   ├── main.py           # Command-line version
│   ├── main-gui.py       # GUI version with customtkinter
│   └── requirements.txt  # Python dependencies
└── README.md             # Project documentation
```

## 💻 Versions

### 1. Command-Line Version (`main.py`)

The command-line version provides a simple, lightweight interface that runs directly in the terminal. It features:

- **Real-time gesture detection** with visual feedback in the webcam window
- **Audio output** through Google Text-to-Speech
- **Stability indicator** showing confidence level of gesture detection
- **Minimal resource usage** for efficient performance
- **Simple controls** - Press ESC to exit

To run the command-line version:
```bash
python main.py
```

### 2. GUI Version (`main-gui.py`)

The GUI version offers a modern, user-friendly interface built with customtkinter. It includes:

- **Beautiful dark-themed interface** with intuitive layout
- **Real-time camera feed** with hand tracking visualization
- **Gesture detection display** with large, clear text
- **Stability progress bar** showing detection confidence
- **Gesture statistics** tracking total detections
- **Sensitivity adjustment** slider for customization
- **Start/Stop camera controls** with visual feedback
- **Available gestures reference** for user guidance

To run the GUI version:
```bash
python main-gui.py
```

## ⚙️ Installation & Setup

### 1️⃣ Clone the repository
```bash
git clone https://github.com/your-username/sign-language-interpreter-bot.git
cd sign-language-interpreter-bot
```

### 2️⃣ Install dependencies
```bash
pip install -r requirements.txt
```

### 3️⃣ Run the application
Choose either version based on your preference:

For command-line version:
```bash
python main.py
```

For GUI version:
```bash
python main-gui.py
```

## 📲 Usage

### Command-Line Version
1. Run `python main.py` in your terminal
2. Position your hand in front of the webcam
3. Make any of the supported gestures
4. The system will display the detected gesture on screen and speak it aloud
5. Press ESC to exit

### GUI Version
1. Run `python main-gui.py` to launch the application
2. Click the "Start Camera" button to begin gesture detection
3. Position your hand in front of the webcam
4. Make any of the supported gestures
5. The system will display the detected gesture and provide audio feedback
6. Use the sensitivity slider to adjust detection stability
7. Click "Stop Camera" or close the window to exit

## 🔧 How It Works

1. The application captures video frames from the default camera using OpenCV
2. MediaPipe processes each frame to track hands and identify hand landmarks
3. The system analyzes the positions of fingers and hand landmarks to detect specific gestures
4. When a gesture is detected with sufficient stability, it is converted to speech using Google TTS
5. The translated text is displayed visually and spoken aloud using Pygame audio playback

## 🤝 Contributing

Contributions are welcome! Feel free to submit issues or pull requests to improve the Sign Language Interpreter Bot.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👥 Authors

- RRH Team

## 🙏 Acknowledgments

- Google MediaPipe for hand tracking technology
- CustomTkinter for the modern GUI components