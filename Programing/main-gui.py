import cv2
import mediapipe as mp
import os
import time
import threading
from gtts import gTTS
from queue import Queue
import pygame
import customtkinter as ctk
from PIL import Image, ImageTk
import numpy as np

# إعدادات CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class SignLanguageApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # إعدادات النافذة
        self.title("Sign Language Interpreter Bot")
        self.geometry("1400x900")
        
        # تهيئة pygame للصوت
        pygame.mixer.init()
        
        # تهيئة Mediapipe
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)
        
        # متغيرات التحكم
        self.cap = None
        self.is_running = False
        self.speech_queue = Queue()
        self.speech_active = True
        
        # متغيرات الإيماءات
        self.last_gesture = None
        self.last_spoken_gesture = None
        self.gesture_stable_count = 0
        self.STABLE_FRAMES = 5
        self.last_speak_time = 0
        self.COOLDOWN_TIME = 1.0
        
        # إحصائيات
        self.gesture_history = []
        self.total_gestures = 0
        
        # بناء الواجهة
        self.create_widgets()
        
        # تشغيل thread النطق
        self.speech_thread = threading.Thread(target=self.speech_worker, daemon=True)
        self.speech_thread.start()
        
        # عند إغلاق النافذة
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def create_widgets(self):
        # إطار رئيسي
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # ====== الشريط الجانبي الأيسر ======
        self.sidebar = ctk.CTkFrame(self, width=300, corner_radius=0)
        self.sidebar.grid(row=0, column=0, rowspan=4, sticky="nsew")
        self.sidebar.grid_rowconfigure(7, weight=1)
        
        # العنوان
        self.logo_label = ctk.CTkLabel(
            self.sidebar, 
            text="Sign Language\nInterpreter",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        # زر تشغيل/إيقاف الكاميرا
        self.start_button = ctk.CTkButton(
            self.sidebar,
            text="▶️ Start Camera",
            command=self.toggle_camera,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#2ecc71",
            hover_color="#27ae60"
        )
        self.start_button.grid(row=1, column=0, padx=20, pady=10)
        
        # معلومات الحالة
        self.status_label = ctk.CTkLabel(
            self.sidebar,
            text="⭕ Camera: OFF",
            font=ctk.CTkFont(size=14),
            text_color="#e74c3c"
        )
        self.status_label.grid(row=2, column=0, padx=20, pady=5)
        
        # فاصل
        ctk.CTkLabel(self.sidebar, text="─" * 30).grid(row=3, column=0, padx=20, pady=10)
        
        # إحصائيات
        self.stats_frame = ctk.CTkFrame(self.sidebar)
        self.stats_frame.grid(row=4, column=0, padx=20, pady=10, sticky="ew")
        
        ctk.CTkLabel(
            self.stats_frame,
            text="📊 Statistics",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=(10, 5))
        
        self.total_label = ctk.CTkLabel(
            self.stats_frame,
            text="Total Gestures: 0",
            font=ctk.CTkFont(size=13)
        )
        self.total_label.pack(pady=5)
        
        self.current_gesture_label = ctk.CTkLabel(
            self.stats_frame,
            text="Current: None",
            font=ctk.CTkFont(size=13)
        )
        self.current_gesture_label.pack(pady=5)
        
        # الإيماءات المتاحة
        self.gestures_frame = ctk.CTkFrame(self.sidebar)
        self.gestures_frame.grid(row=5, column=0, padx=20, pady=10, sticky="ew")
        
        ctk.CTkLabel(
            self.gestures_frame,
            text="✋ Available Gestures",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=(10, 5))
        
        gestures = [
            "👋 Hello - Open palm",
            "👍 Good - Thumbs up",
            "👎 Bad - Thumbs down",
            "✌️ Victory - Peace sign",
            "👌 OK - Circle",
            "❤️ Love - I love you"
        ]
        
        for gesture in gestures:
            ctk.CTkLabel(
                self.gestures_frame,
                text=gesture,
                font=ctk.CTkFont(size=11),
                anchor="w"
            ).pack(pady=2, padx=10, anchor="w")
        
        # إعدادات
        self.settings_frame = ctk.CTkFrame(self.sidebar)
        self.settings_frame.grid(row=6, column=0, padx=20, pady=10, sticky="ew")
        
        ctk.CTkLabel(
            self.settings_frame,
            text="⚙️ Settings",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=(10, 5))
        
        # Sensitivity slider
        ctk.CTkLabel(
            self.settings_frame,
            text="Sensitivity:",
            font=ctk.CTkFont(size=12)
        ).pack(pady=(5, 0))
        
        self.sensitivity_slider = ctk.CTkSlider(
            self.settings_frame,
            from_=3,
            to=15,
            number_of_steps=12,
            command=self.update_sensitivity
        )
        self.sensitivity_slider.set(5)
        self.sensitivity_slider.pack(pady=5, padx=10)
        
        # معلومات عن المطور
        self.info_label = ctk.CTkLabel(
            self.sidebar,
            text="Powered by RRH Team",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        )
        self.info_label.grid(row=8, column=0, padx=20, pady=(10, 20))
        
        # ====== المنطقة الرئيسية ======
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)
        
        # عرض الكاميرا
        self.camera_label = ctk.CTkLabel(
            self.main_frame,
            text="📷\n\nCamera is OFF\n\nClick 'Start Camera' to begin",
            font=ctk.CTkFont(size=20),
            fg_color="#2c3e50",
            corner_radius=10
        )
        self.camera_label.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # شريط الحالة السفلي
        self.bottom_frame = ctk.CTkFrame(self.main_frame, height=100)
        self.bottom_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.bottom_frame.grid_columnconfigure(0, weight=1)
        
        # الإيماءة المكتشفة
        self.detected_label = ctk.CTkLabel(
            self.bottom_frame,
            text="🎯 Detected: Waiting...",
            font=ctk.CTkFont(size=18, weight="bold"),
            fg_color="#34495e",
            corner_radius=10,
            height=40
        )
        self.detected_label.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        
        # شريط الاستقرار
        self.stability_frame = ctk.CTkFrame(self.bottom_frame)
        self.stability_frame.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="ew")
        
        ctk.CTkLabel(
            self.stability_frame,
            text="Stability:",
            font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=(10, 5))
        
        self.stability_bar = ctk.CTkProgressBar(self.stability_frame)
        self.stability_bar.pack(side="left", fill="x", expand=True, padx=10, pady=10)
        self.stability_bar.set(0)
        
        self.stability_percent = ctk.CTkLabel(
            self.stability_frame,
            text="0%",
            font=ctk.CTkFont(size=12)
        )
        self.stability_percent.pack(side="left", padx=(0, 10))
    
    def update_sensitivity(self, value):
        self.STABLE_FRAMES = int(value)
    
    def toggle_camera(self):
        if not self.is_running:
            self.start_camera()
        else:
            self.stop_camera()
    
    def start_camera(self):
        self.cap = cv2.VideoCapture(0)
        if self.cap.isOpened():
            self.is_running = True
            self.start_button.configure(
                text="⏸️ Stop Camera",
                fg_color="#e74c3c",
                hover_color="#c0392b"
            )
            self.status_label.configure(
                text="✅ Camera: ON",
                text_color="#2ecc71"
            )
            self.update_frame()
        else:
            self.camera_label.configure(
                text="❌ Error: Could not open camera"
            )
    
    def stop_camera(self):
        self.is_running = False
        if self.cap:
            self.cap.release()
        self.start_button.configure(
            text="▶️ Start Camera",
            fg_color="#2ecc71",
            hover_color="#27ae60"
        )
        self.status_label.configure(
            text="⭕ Camera: OFF",
            text_color="#e74c3c"
        )
        self.camera_label.configure(
            text="📷\n\nCamera is OFF\n\nClick 'Start Camera' to begin"
        )
    
    def update_frame(self):
        if self.is_running and self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.flip(frame, 1)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = self.hands.process(rgb_frame)
                
                detected_gesture = None
                
                if result.multi_hand_landmarks:
                    for hand_landmarks in result.multi_hand_landmarks:
                        self.mp_drawing.draw_landmarks(
                            frame,
                            hand_landmarks,
                            self.mp_hands.HAND_CONNECTIONS
                        )
                        gesture = self.detect_gesture(hand_landmarks.landmark)
                        
                        if gesture:
                            detected_gesture = gesture
                            
                            # عرض النص على الفريم
                            cv2.putText(
                                frame, gesture,
                                (50, 80),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                2, (0, 255, 0), 3
                            )
                            
                            if gesture == self.last_gesture:
                                self.gesture_stable_count += 1
                            else:
                                self.gesture_stable_count = 1
                                self.last_gesture = gesture
                            
                            # تحديث شريط الاستقرار
                            stability = min(1.0, self.gesture_stable_count / self.STABLE_FRAMES)
                            self.stability_bar.set(stability)
                            self.stability_percent.configure(text=f"{int(stability * 100)}%")
                            
                            current_time = time.time()
                            if (self.gesture_stable_count >= self.STABLE_FRAMES and 
                                gesture != self.last_spoken_gesture and
                                (current_time - self.last_speak_time) > self.COOLDOWN_TIME):
                                
                                self.speak_async(gesture)
                                self.last_spoken_gesture = gesture
                                self.last_speak_time = current_time
                                self.total_gestures += 1
                                self.gesture_history.append(gesture)
                                
                                # تحديث الإحصائيات
                                self.total_label.configure(text=f"Total Gestures: {self.total_gestures}")
                                self.detected_label.configure(
                                    text=f"🎯 Detected: {gesture}",
                                    text_color="#2ecc71"
                                )
                else:
                    if self.last_gesture is not None:
                        self.last_gesture = None
                        self.gesture_stable_count = 0
                        self.stability_bar.set(0)
                        self.stability_percent.configure(text="0%")
                
                # تحديث النص الحالي
                if detected_gesture:
                    self.current_gesture_label.configure(text=f"Current: {detected_gesture}")
                else:
                    self.current_gesture_label.configure(text="Current: None")
                
                # عرض الفريم
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                image = Image.fromarray(frame)
                
                # تغيير حجم الصورة لتناسب النافذة
                image = image.resize((1000, 750), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(image)
                
                self.camera_label.configure(image=photo, text="")
                self.camera_label.image = photo
            
            self.after(10, self.update_frame)
    
    def detect_gesture(self, landmarks):
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        middle_tip = landmarks[12]
        ring_tip = landmarks[16]
        pinky_tip = landmarks[20]
        
        thumb_mcp = landmarks[2]
        index_mcp = landmarks[5]
        index_pip = landmarks[6]
        middle_mcp = landmarks[9]
        middle_pip = landmarks[10]
        ring_mcp = landmarks[13]
        ring_pip = landmarks[14]
        pinky_mcp = landmarks[17]
        pinky_pip = landmarks[18]
        
        def distance(a, b):
            return ((a.x - b.x)**2 + (a.y - b.y)**2)**0.5
        
        thumb_open = thumb_tip.y < thumb_mcp.y
        index_open = index_tip.y < index_mcp.y
        middle_open = middle_tip.y < middle_mcp.y
        ring_open = ring_tip.y < ring_mcp.y
        pinky_open = pinky_tip.y < pinky_mcp.y
        
        thumb_closed = thumb_tip.y > thumb_mcp.y
        index_closed = index_tip.y > index_mcp.y
        middle_closed = middle_tip.y > middle_mcp.y
        ring_closed = ring_tip.y > ring_mcp.y
        pinky_closed = pinky_tip.y > pinky_mcp.y
        
        if index_open and middle_open and ring_open and pinky_open and thumb_open:
            if (index_tip.y < index_pip.y and middle_tip.y < middle_pip.y and 
                ring_tip.y < ring_pip.y and pinky_tip.y < pinky_pip.y):
                return "Hello"
        
        elif (thumb_tip.y < thumb_mcp.y and thumb_tip.x > thumb_mcp.x - 0.05 and
              index_closed and middle_closed and ring_closed and pinky_closed):
            return "Good"
        
        elif (thumb_tip.y > thumb_mcp.y and thumb_tip.x > thumb_mcp.x - 0.05 and
              index_closed and middle_closed and ring_closed and pinky_closed):
            return "Bad"
        
        elif (index_open and middle_open and ring_closed and pinky_closed and thumb_closed):
            index_straight = index_tip.y < index_pip.y
            middle_straight = middle_tip.y < middle_pip.y
            if index_straight and middle_straight:
                return "Victory"
        
        elif distance(thumb_tip, index_tip) < 0.05 and middle_open and ring_open and pinky_open:
            return "OK"
        
        elif (thumb_tip.x < index_tip.x and thumb_tip.x < middle_tip.x and
              index_tip.y < middle_tip.y and ring_closed and pinky_closed):
            return "Love"
        
        return None
    
    def speech_worker(self):
        gesture_count = 0
        while self.speech_active:
            try:
                text = self.speech_queue.get(timeout=0.1)
                if text:
                    gesture_count += 1
                    audio_file = f"../Media/audio/temp_gesture_{gesture_count}.mp3"
                    
                    try:
                        tts = gTTS(text=text, lang='en', slow=False)
                        tts.save(audio_file)
                        
                        pygame.mixer.music.load(audio_file)
                        pygame.mixer.music.play()
                        
                        while pygame.mixer.music.get_busy():
                            time.sleep(0.1)
                        
                        time.sleep(0.2)
                        try:
                            os.remove(audio_file)
                        except:
                            pass
                            
                    except Exception as e:
                        print(f"Error playing audio: {e}")
                        
            except:
                continue
    
    def speak_async(self, text):
        self.speech_queue.put(text)
    
    def on_closing(self):
        self.is_running = False
        self.speech_active = False
        if self.cap:
            self.cap.release()
        pygame.mixer.quit()
        self.destroy()

if __name__ == "__main__":
    app = SignLanguageApp()
    app.mainloop()