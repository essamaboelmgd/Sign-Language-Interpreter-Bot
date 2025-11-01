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
import tkinter as tk

# تهيئة pygame للصوت
pygame.mixer.init()

# تهيئة customtkinter
ctk.set_appearance_mode("Dark")  # Modes: "System" (default), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (default), "green", "dark-blue"

# Queue للصوت
speech_queue = Queue()
speech_active = True

def speech_worker():
    """Worker thread للتعامل مع النطق"""
    gesture_count = 0
    while speech_active:
        try:
            text = speech_queue.get(timeout=0.1)
            if text:
                print(f"🎤 Now speaking: {text}")
                
                # إنشاء ملف صوتي مؤقت باسم بسيط
                gesture_count += 1
                audio_file = f"../Media/audio/temp_gesture_{gesture_count}.mp3"
                
                try:
                    tts = gTTS(text=text, lang='en', slow=False)
                    tts.save(audio_file)
                    
                    # تشغيل الصوت باستخدام pygame
                    pygame.mixer.music.load(audio_file)
                    pygame.mixer.music.play()
                    
                    # انتظار انتهاء التشغيل
                    while pygame.mixer.music.get_busy():
                        time.sleep(0.1)
                    
                    print(f"✅ Finished speaking: {text}")
                    
                    # حذف الملف بعد التشغيل
                    time.sleep(0.2)
                    try:
                        os.remove(audio_file)
                    except:
                        pass
                        
                except Exception as e:
                    print(f"❌ Error playing audio: {e}")
                    
        except:
            continue

# تشغيل thread النطق
speech_thread = threading.Thread(target=speech_worker, daemon=True)
speech_thread.start()

def speak_async(text):
    """إضافة نص للنطق"""
    speech_queue.put(text)

class SignLanguageInterpreterApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # تهيئة المتغيرات
        self.cap = None
        self.hands = None
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.is_camera_active = False
        self.last_gesture = None
        self.last_spoken_gesture = None
        self.gesture_stable_count = 0
        self.STABLE_FRAMES = 5
        self.last_speak_time = 0
        self.COOLDOWN_TIME = 1.0
        
        # إعداد النافذة الرئيسية
        self.title("Sign Language Interpreter Bot")
        self.geometry("1200x700")
        self.minsize(1000, 600)
        
        # إنشاء واجهة المستخدم
        self.create_widgets()
        
        # تهيئة Mediapipe
        self.initialize_mediapipe()
        
        # بدء تحديث الكاميرا
        self.update_camera()
    
    def create_widgets(self):
        # إنشاء إطار رئيسي
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # عنوان التطبيق
        self.title_label = ctk.CTkLabel(
            self.main_frame, 
            text="Sign Language Interpreter Bot", 
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#1E90FF"
        )
        self.title_label.pack(pady=(10, 20))
        
        # إنشاء إطارين أفقيين
        self.content_frame = ctk.CTkFrame(self.main_frame)
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # الجانب الأيسر - عرض الكاميرا
        self.camera_frame = ctk.CTkFrame(self.content_frame)
        self.camera_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # تسمية الكاميرا
        self.camera_label = ctk.CTkLabel(
            self.camera_frame, 
            text="Camera Feed", 
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.camera_label.pack(pady=(10, 5))
        
        # عرض الكاميرا
        self.camera_canvas = ctk.CTkCanvas(self.camera_frame, width=640, height=480, bg="black")
        self.camera_canvas.pack(padx=20, pady=(0, 20))
        
        # الجانب الأيمن - المعلومات والتحكم
        self.info_frame = ctk.CTkFrame(self.content_frame, width=300)
        self.info_frame.pack(side="right", fill="y", padx=(10, 0))
        self.info_frame.pack_propagate(False)
        
        # معلومات الإيماءة الحالية
        self.gesture_info_label = ctk.CTkLabel(
            self.info_frame, 
            text="Current Gesture", 
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.gesture_info_label.pack(pady=(20, 10))
        
        self.gesture_display = ctk.CTkLabel(
            self.info_frame, 
            text="No gesture detected", 
            font=ctk.CTkFont(size=20, weight="bold"),
            fg_color="#2A2A2A",
            corner_radius=10,
            height=60
        )
        self.gesture_display.pack(fill="x", padx=20, pady=(0, 20))
        
        # شريط الاستقرار
        self.stability_label = ctk.CTkLabel(
            self.info_frame, 
            text="Gesture Stability", 
            font=ctk.CTkFont(size=16)
        )
        self.stability_label.pack(pady=(0, 10))
        
        self.stability_progress = ctk.CTkProgressBar(self.info_frame)
        self.stability_progress.pack(fill="x", padx=20, pady=(0, 20))
        self.stability_progress.set(0)
        
        # معلومات الإيماءات المتاحة
        self.available_gestures_label = ctk.CTkLabel(
            self.info_frame, 
            text="Available Gestures", 
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.available_gestures_label.pack(pady=(10, 10))
        
        # قائمة الإيماءات
        gestures = [
            "👋 Hello - Open palm",
            "👍 Good - Thumbs up",
            "👎 Bad - Thumbs down",
            "✌️ Victory - Peace sign",
            "👌 OK - Circle with thumb and index",
            "❤️ Love - I love you sign"
        ]
        
        self.gestures_textbox = ctk.CTkTextbox(self.info_frame, height=150)
        self.gestures_textbox.pack(fill="x", padx=20, pady=(0, 20))
        self.gestures_textbox.insert("0.0", "\n".join(gestures))
        self.gestures_textbox.configure(state="disabled")
        
        # لوحة التحكم
        self.controls_label = ctk.CTkLabel(
            self.info_frame, 
            text="Controls", 
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.controls_label.pack(pady=(10, 10))
        
        # زر تشغيل/إيقاف الكاميرا
        self.camera_button = ctk.CTkButton(
            self.info_frame, 
            text="Start Camera", 
            command=self.toggle_camera,
            font=ctk.CTkFont(size=16, weight="bold"),
            height=40
        )
        self.camera_button.pack(fill="x", padx=20, pady=(0, 10))
        
        # زر الخروج
        self.exit_button = ctk.CTkButton(
            self.info_frame, 
            text="Exit", 
            command=self.on_closing,
            fg_color="#FF4500",
            hover_color="#FF6347",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=40
        )
        self.exit_button.pack(fill="x", padx=20, pady=(0, 20))
        
        # حالة النظام
        self.status_label = ctk.CTkLabel(
            self.main_frame, 
            text="Status: Ready", 
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.status_label.pack(pady=(0, 10))
    
    def initialize_mediapipe(self):
        # تعريف نموذج اليد
        self.hands = self.mp_hands.Hands(
            min_detection_confidence=0.7, 
            min_tracking_confidence=0.7
        )
    
    def toggle_camera(self):
        if not self.is_camera_active:
            # تشغيل الكاميرا
            self.cap = cv2.VideoCapture(0)
            if self.cap.isOpened():
                self.is_camera_active = True
                self.camera_button.configure(text="Stop Camera")
                self.status_label.configure(text="Status: Camera Active", text_color="green")
            else:
                self.status_label.configure(text="Status: Camera Error", text_color="red")
        else:
            # إيقاف الكاميرا
            if self.cap:
                self.cap.release()
            self.is_camera_active = False
            self.camera_button.configure(text="Start Camera")
            self.status_label.configure(text="Status: Camera Stopped", text_color="gray")
            # مسح عرض الكاميرا
            self.camera_canvas.delete("all")
            self.gesture_display.configure(text="No gesture detected")
            self.stability_progress.set(0)
    
    def calculate_angle(self, a, b, c):
        import math
        ba = [a.x - b.x, a.y - b.y]
        bc = [c.x - b.x, c.y - b.y]
        cosine_angle = (ba[0] * bc[0] + ba[1] * bc[1]) / (
            (ba[0]**2 + ba[1]**2)**0.5 * (bc[0]**2 + bc[1]**2)**0.5
        )
        cosine_angle = max(-1, min(1, cosine_angle))
        angle = math.acos(cosine_angle) * 180 / math.pi
        return angle
    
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
        
        try:
            self.calculate_angle(landmarks[2], landmarks[3], landmarks[4])
            self.calculate_angle(landmarks[5], landmarks[6], landmarks[8])
            self.calculate_angle(landmarks[9], landmarks[10], landmarks[12])
            self.calculate_angle(landmarks[13], landmarks[14], landmarks[16])
            self.calculate_angle(landmarks[17], landmarks[18], landmarks[20])
        except:
            return None
        
        # التحقق من فتح الأصابع (مقارنة مع المفاصل)
        thumb_open = thumb_tip.y < thumb_mcp.y
        index_open = index_tip.y < index_mcp.y
        middle_open = middle_tip.y < middle_mcp.y
        ring_open = ring_tip.y < ring_mcp.y
        pinky_open = pinky_tip.y < pinky_mcp.y
        
        # التحقق من إغلاق الأصابع
        thumb_closed = thumb_tip.y > thumb_mcp.y
        index_closed = index_tip.y > index_mcp.y
        middle_closed = middle_tip.y > middle_mcp.y
        ring_closed = ring_tip.y > ring_mcp.y
        pinky_closed = pinky_tip.y > pinky_mcp.y
        
        # التعرف على الإيماءات بدقة أكبر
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
        
        # تحسين حساسية إيماءة Victory
        elif (index_open and middle_open and ring_closed and pinky_closed and thumb_closed):
            # التحقق من أن السبابة والوسطى مفتوحتان ومتباعدتان قليلاً
            index_straight = index_tip.y < index_pip.y
            middle_straight = middle_tip.y < middle_pip.y
            fingers_apart = abs(index_tip.x - middle_tip.x) > 0.02
            if index_straight and middle_straight:
                return "Victory"
        
        elif distance(thumb_tip, index_tip) < 0.05 and middle_open and ring_open and pinky_open:
            return "OK"
        
        elif (thumb_tip.x < index_tip.x and thumb_tip.x < middle_tip.x and
              index_tip.y < middle_tip.y and ring_closed and pinky_closed):
            return "Love"
        
        return None
    
    def update_camera(self):
        if self.is_camera_active and self.cap and self.cap.isOpened():
            success, frame = self.cap.read()
            if success:
                # عكس الصورة
                frame = cv2.flip(frame, 1)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = self.hands.process(rgb_frame)
                
                # رسم التتبع على الإطار
                if result.multi_hand_landmarks:
                    for hand_landmarks in result.multi_hand_landmarks:
                        self.mp_drawing.draw_landmarks(
                            frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS
                        )
                    
                    # اكتشاف الإيماءة
                    gesture = self.detect_gesture(result.multi_hand_landmarks[0].landmark)
                    
                    if gesture:
                        # تحديث عرض الإيماءة
                        self.gesture_display.configure(text=gesture)
                        
                        # تحديث شريط الاستقرار
                        if gesture == self.last_gesture:
                            self.gesture_stable_count += 1
                        else:
                            self.gesture_stable_count = 1
                            self.last_gesture = gesture
                        
                        stability_percent = min(1.0, self.gesture_stable_count / self.STABLE_FRAMES)
                        self.stability_progress.set(stability_percent)
                        
                        # التحدث عند الاستقرار
                        current_time = time.time()
                        if (self.gesture_stable_count >= self.STABLE_FRAMES and 
                            gesture != self.last_spoken_gesture and
                            (current_time - self.last_speak_time) > self.COOLDOWN_TIME):
                            
                            print(f"\n🔊 Detected gesture: {gesture}")
                            speak_async(gesture)
                            self.last_spoken_gesture = gesture
                            self.last_speak_time = current_time
                    else:
                        # إعادة تعيين عند عدم اكتشاف إيماءة
                        if self.last_gesture is not None:
                            self.last_gesture = None
                            self.gesture_stable_count = 0
                            self.stability_progress.set(0)
                else:
                    # إعادة تعيين عند عدم اكتشاف يد
                    if self.last_gesture is not None:
                        self.last_gesture = None
                        self.gesture_stable_count = 0
                        self.stability_progress.set(0)
                        self.gesture_display.configure(text="No gesture detected")
                
                # عرض الإطار في واجهة المستخدم
                self.display_frame(frame)
        
        # الاستمرار في التحديث
        self.after(30, self.update_camera)  # تحديث كل 30 مللي ثانية
    
    def display_frame(self, frame):
        # تحويل إطار OpenCV إلى صورة Tkinter
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_resized = cv2.resize(frame_rgb, (640, 480))
        photo = ImageTk.PhotoImage(image=Image.fromarray(frame_resized))
        
        # عرض الصورة في canvas
        self.camera_canvas.create_image(0, 0, image=photo, anchor=tk.NW)
        self.camera_canvas.image = photo  # الاحتفاظ بمرجع للصورة لمنع جمع القمامة
    
    def on_closing(self):
        # إيقاف الكاميرا
        if self.cap:
            self.cap.release()
        
        # إيقاف thread الصوت
        global speech_active
        speech_active = False
        
        # إيقاف pygame
        pygame.mixer.quit()
        
        # إغلاق التطبيق
        self.destroy()

if __name__ == "__main__":
    app = SignLanguageInterpreterApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()