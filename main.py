import cv2
import numpy as np
import pyautogui
import wmi
import os
import time
import json
import tkinter as tk
from tkinter import messagebox, scrolledtext

# --- بيانات النظام والتواصل ---
SYSTEM_NAME = "Mida - Smart System"
CONTACT_EMAIL = "midaactiv@gmail.com"
CONTACT_PHONE = "011536404"
FACEBOOK_PAGE = "Mida Active - ميدا اكتيف"
WHITELIST_FILE = "whitelist.txt"
CALIB_FILE = "mida_config.json"

# --- اتفاقية الاستخدام ---
LICENSE_TEXT = f"""
اتفاقية استخدام نظام {SYSTEM_NAME}:
1. هذا البرنامج مخصص للعمل مع كاميرات معتمدة فقط.
2. لا يجوز إعادة بيع البرنامج بدون تصريح من المطور.
3. الدعم الفني متوفر عبر الوسائل التالية:
   - البريد: {CONTACT_EMAIL}
   - موبايل: {CONTACT_PHONE}
   - فيسبوك: {FACEBOOK_PAGE}
   
اضغط 'موافق' للبدء في تشغيل النظام.
"""

def verify_hardware():
    if not os.path.exists(WHITELIST_FILE): return False
    with open(WHITELIST_FILE, "r") as f:
        allowed = [line.strip() for line in f.readlines() if line.strip()]
    try:
        c = wmi.WMI()
        for device in c.Win32_PnPEntity(ConfigManagerErrorCode=0):
            if any(a_id in str(device.DeviceID) for a_id in allowed): return True
        return False
    except: return False

class MidaSystem:
    def __init__(self):
        self.points = []
        self.matrix = None
        self.screen_w, self.screen_h = pyautogui.size()
        self.last_x, self.last_y = 0, 0
        self.stay_start_time = None

    def show_license(self):
        root = tk.Tk()
        root.title(f"Welcome to {SYSTEM_NAME}")
        label = tk.Label(root, text=f"نظام {SYSTEM_NAME}", font=("Arial", 16, "bold"))
        label.pack(pady=10)
        text_area = scrolledtext.ScrolledText(root, width=50, height=10)
        text_area.insert(tk.INSERT, LICENSE_TEXT)
        text_area.configure(state='disabled')
        text_area.pack(pady=10, padx=10)
        
        btn = tk.Button(root, text="أوافق وأريد البدء", command=root.destroy, bg="green", fg="white")
        btn.pack(pady=10)
        root.mainloop()

    def run(self):
        self.show_license()
        
        if not verify_hardware():
            messagebox.showerror("خطأ التصريح", "عذراً، الكاميرا غير مسجلة في نظام Mida.\nتواصل معنا: " + CONTACT_PHONE)
            return

        cap = cv2.VideoCapture(0)
        
        # تحميل المعايرة أو بدئها
        if os.path.exists(CALIB_FILE):
            with open(CALIB_FILE, "r") as f: self.points = json.load(f)
        else:
            cv2.namedWindow("Mida Calibration")
            cv2.setMouseCallback("Mida Calibration", lambda e,x,y,f,p: self.points.append([x,y]) if e==cv2.EVENT_LBUTTONDOWN and len(self.points)<4 else None)
            while len(self.points) < 4:
                ret, frame = cap.read()
                cv2.putText(frame, f"Click Corner {len(self.points)+1}/4", (10,50), 1, 2, (0,255,0), 2)
                cv2.imshow("Mida Calibration", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'): return
            with open(CALIB_FILE, "w") as f: json.dump(self.points, f)
            cv2.destroyWindow("Mida Calibration")

        pts1, pts2 = np.float32(self.points), np.float32([[0,0],[self.screen_w,0],[self.screen_w,self.screen_h],[0,self.screen_h]])
        self.matrix = cv2.getPerspectiveTransform(pts1, pts2)

        while True:
            ret, frame = cap.read()
            gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (7,7), 0)
            _, maxVal, _, maxLoc = cv2.minMaxLoc(gray)

            if maxVal > 240:
                pt = cv2.perspectiveTransform(np.array([[list(maxLoc)]], dtype='float32'), self.matrix)
                tx, ty = int(pt[0][0][0]), int(pt[0][0][1])
                pyautogui.moveTo(tx, ty, _pause=False)
                # (هنا منطق الكليكات التلقائية)
            
            cv2.imshow(f"{SYSTEM_NAME} - Live", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'): break
            if key == ord('c'): # إعادة المعايرة
                if os.path.exists(CALIB_FILE): os.remove(CALIB_FILE)
                break

        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    MidaSystem().run()
              
