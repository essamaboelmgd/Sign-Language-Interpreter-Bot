import cv2
import mediapipe as mp
import os
import time
import threading
from gtts import gTTS
from queue import Queue
import pygame

# تهيئة pygame للصوت
pygame.mixer.init()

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

# فتح الكاميرا
cap = cv2.VideoCapture(0)

# تهيئة Mediapipe لتتبع اليد
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

# تعريف نموذج اليد
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)

def calculate_angle(a, b, c):
    import math
    ba = [a.x - b.x, a.y - b.y]
    bc = [c.x - b.x, c.y - b.y]
    cosine_angle = (ba[0] * bc[0] + ba[1] * bc[1]) / (
        (ba[0]**2 + ba[1]**2)**0.5 * (bc[0]**2 + bc[1]**2)**0.5
    )
    cosine_angle = max(-1, min(1, cosine_angle))
    angle = math.acos(cosine_angle) * 180 / math.pi
    return angle

def detect_gesture(landmarks):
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
        calculate_angle(landmarks[2], landmarks[3], landmarks[4])
        calculate_angle(landmarks[5], landmarks[6], landmarks[8])
        calculate_angle(landmarks[9], landmarks[10], landmarks[12])
        calculate_angle(landmarks[13], landmarks[14], landmarks[16])
        calculate_angle(landmarks[17], landmarks[18], landmarks[20])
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

last_gesture = None
last_spoken_gesture = None
gesture_stable_count = 0
STABLE_FRAMES = 5  # تقليل عدد الإطارات المطلوبة للاستقرار
last_speak_time = 0
COOLDOWN_TIME = 1.0  # تقليل وقت الانتظار

print("=" * 50)
print("✅ Sign Language Interpreter Started!")
print("📹 Show your hand gestures to the camera")
print("🔊 Using Google TTS + Pygame for audio")
print("❌ Press ESC to exit")
print("=" * 50)
print("\nGestures available:")
print("  👋 Hello - Open palm (all fingers up)")
print("  👍 Good - Thumbs up")
print("  👎 Bad - Thumbs down")
print("  ✌️  Victory - Peace sign")
print("  👌 OK - Thumb and index finger circle")
print("  ❤️  Love - I love you sign")
print("=" * 50 + "\n")

while cap.isOpened():
    success, frame = cap.read()
    if not success:
        break

    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb_frame)

    if result.multi_hand_landmarks:
        for hand_landmarks in result.multi_hand_landmarks:
            mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            gesture = detect_gesture(hand_landmarks.landmark)
            
            if gesture:
                # عرض النص على الشاشة بحجم أكبر
                cv2.putText(frame, gesture, (50, 80), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 255, 0), 3)
                
                # عرض شريط الاستقرار
                stability_percent = min(100, int((gesture_stable_count / STABLE_FRAMES) * 100))
                cv2.rectangle(frame, (50, 120), (50 + stability_percent * 5, 140), (0, 255, 0), -1)
                cv2.putText(frame, f"Stability: {stability_percent}%", (50, 170), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                if gesture == last_gesture:
                    gesture_stable_count += 1
                else:
                    gesture_stable_count = 1
                    last_gesture = gesture
                
                current_time = time.time()
                if (gesture_stable_count >= STABLE_FRAMES and 
                    gesture != last_spoken_gesture and
                    (current_time - last_speak_time) > COOLDOWN_TIME):
                    
                    print(f"\n🔊 Detected gesture: {gesture}")
                    speak_async(gesture)
                    last_spoken_gesture = gesture
                    last_speak_time = current_time
    else:
        if last_gesture is not None:
            last_gesture = None
            gesture_stable_count = 0

    cv2.imshow('Sign Language Interpreter Bot', frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

print("\n👋 Shutting down...")
speech_active = False
time.sleep(0.5)
cap.release()
cv2.destroyAllWindows()
pygame.mixer.quit()