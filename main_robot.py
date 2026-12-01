import cv2
import numpy as np
import serial
import time

# ================= CONFIGURARE HARDWARE =================
URL_CAMERA = 'http://192.168.1.132:4747/video'
PORT_ARDUINO = 'COM4'
BAUD_RATE = 115200

UNGHI_NEUTRU = 90
UNGHI_MIN = 60      # Limită mecanică minimă de siguranță
UNGHI_MAX = 120     # Limită mecanică maximă de siguranță

# Sensul de rotație al fiecărui servomotor (1 sau -1)
# Schimbă în -1 dacă un braț coboară în loc să ridice platanul
DIR_S1 = 1
DIR_S2 = 1
DIR_S3 = 1

# Valori HSV inițiale (înlocuiește-le cu valorile găsite în regraj_pid.py)
HSV_INIT = {
    "Hmin": 0,   "Hmax": 179,
    "Smin": 100, "Smax": 255,
    "Vmin": 100, "Vmax": 255
}

# Coordonatele țintă inițiale (centrul cadrului 640x480)
target_x, target_y = 320, 240


def nimic(x):
    pass


def seteaza_tinta(event, x, y, flags, param):
    """Permite recalibrarea centrului platanului printr-un click stânga."""
    global target_x, target_y
    if event == cv2.EVENT_LBUTTONDOWN:
        target_x, target_y = x, y
        print(f"Centru țintă actualizat la: ({target_x}, {target_y})")


def trimite_unghiuri(arduino, s1, s2, s3):
    """Formatează și trimite cele 3 unghiuri către Arduino."""
    if arduino is not None and arduino.is_open:
        mesaj = f"{s1},{s2},{s3}\n"
        arduino.write(mesaj.encode('utf-8'))


# ================= INIȚIALIZARE ARDUINO =================
arduino = None
try:
    print(f"Conectare la Arduino pe {PORT_ARDUINO}...")
    arduino = serial.Serial(PORT_ARDUINO, BAUD_RATE, timeout=1)
    time.sleep(2)  # Așteptăm resetarea plăcii Arduino
    trimite_unghiuri(arduino, UNGHI_NEUTRU, UNGHI_NEUTRU, UNGHI_NEUTRU)
    print("Arduino conectat! Platforma este la 90,90,90.")
except Exception as e:
    print(f"Atenție: Nu s-a putut deschide {PORT_ARDUINO} ({e}).")
    print("Programul va rula în mod vizual (fără trimitere pe serial).")

# ================= INIȚIALIZARE CAMERĂ =================
cap = cv2.VideoCapture(URL_CAMERA)
if not cap.isOpened():
    print("Eroare: Nu m-am putut conecta la DroidCam. Verifică IP-ul și Wi-Fi-ul!")
    if arduino and arduino.is_open:
        arduino.close()
    exit()

# ================= FERESTRE & SLIDERE =================
cv2.namedWindow("Ball on Plate - Control")
cv2.setMouseCallback("Ball on Plate - Control", seteaza_tinta)

cv2.namedWindow("Reglaj HSV & PID")
cv2.createTrackbar("Hmin", "Reglaj HSV & PID", HSV_INIT["Hmin"], 179, nimic)
cv2.createTrackbar("Hmax", "Reglaj HSV & PID", HSV_INIT["Hmax"], 179, nimic)
cv2.createTrackbar("Smin", "Reglaj HSV & PID", HSV_INIT["Smin"], 255, nimic)
cv2.createTrackbar("Smax", "Reglaj HSV & PID", HSV_INIT["Smax"], 255, nimic)
cv2.createTrackbar("Vmin", "Reglaj HSV & PID", HSV_INIT["Vmin"], 255, nimic)
cv2.createTrackbar("Vmax", "Reglaj HSV & PID", HSV_INIT["Vmax"], 255, nimic)

# Slidere PID (scalate pentru reglaj fin: Kp/100, Ki/1000, Kd/100)
cv2.createTrackbar("Kp (x100)",  "Reglaj HSV & PID", 8,   100, nimic)
cv2.createTrackbar("Ki (x1000)", "Reglaj HSV & PID", 0,   100, nimic)
cv2.createTrackbar("Kd (x100)",  "Reglaj HSV & PID", 4,   100, nimic)

# ================= VARIABILE PID =================
integral_x, integral_y = 0.0, 0.0
prev_err_x, prev_err_y = 0.0, 0.0
prev_time = time.time()
ultimele_unghiuri = (UNGHI_NEUTRU, UNGHI_NEUTRU, UNGHI_NEUTRU)

print("Control activ! Click pe imagine pentru a muta centrul | 'r' = reset PID | 'q' = ieșire.")

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Cadru pierdut de la cameră...")
            continue

        frame = cv2.resize(frame, (640, 480))

        # Calcul interval de timp real dt (protejat la variații de FPS pe Wi-Fi)
        now = time.time()
        dt = np.clip(now - prev_time, 0.001, 0.1)
        prev_time = now

        # Citire parametri HSV și PID din slidere
        hmin = cv2.getTrackbarPos("Hmin", "Reglaj HSV & PID")
        hmax = cv2.getTrackbarPos("Hmax", "Reglaj HSV & PID")
        smin = cv2.getTrackbarPos("Smin", "Reglaj HSV & PID")
        smax = cv2.getTrackbarPos("Smax", "Reglaj HSV & PID")
        vmin = cv2.getTrackbarPos("Vmin", "Reglaj HSV & PID")
        vmax = cv2.getTrackbarPos("Vmax", "Reglaj HSV & PID")

        kp = cv2.getTrackbarPos("Kp (x100)",  "Reglaj HSV & PID") / 100.0
        ki = cv2.getTrackbarPos("Ki (x1000)", "Reglaj HSV & PID") / 1000.0
        kd = cv2.getTrackbarPos("Kd (x100)",  "Reglaj HSV & PID") / 100.0

        # Procesare imagine (identică cu regraj_pid.py)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, np.array([hmin, smin, vmin]), np.array([hmax, smax, vmax]))
        mask = cv2.erode(mask, None, iterations=2)
        mask = cv2.dilate(mask, None, iterations=2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Desenăm ținta (centrul platanului)
        cv2.drawMarker(frame, (target_x, target_y), (0, 0, 255), cv2.MARKER_CROSS, 20, 2)

        bila_detectata = False

        if len(contours) > 0:
            c = max(contours, key=cv2.contourArea)
            ((x, y), r) = cv2.minEnclosingCircle(c)

            if r > 10:
                bila_detectata = True

                # 1. Eroarea de poziție (în pixeli)
                err_x = target_x - x
                err_y = target_y - y

                # 2. Termenul Integral (cu limitare anti-windup)
                integral_x = np.clip(integral_x + err_x * dt, -300.0, 300.0)
                integral_y = np.clip(integral_y + err_y * dt, -300.0, 300.0)

                # 3. Termenul Derivativ
                deriv_x = (err_x - prev_err_x) / dt
                deriv_y = (err_y - prev_err_y) / dt

                prev_err_x, prev_err_y = err_x, err_y

                # 4. Comanda PID pe axele X și Y (în grade de înclinare)
                out_x = kp * err_x + ki * integral_x + kd * deriv_x
                out_y = kp * err_y + ki * integral_y + kd * deriv_y

                # 5. Proiecția pe cele 3 servomotoare dispuse la 120 de grade
                # S1 pe axa Y (0°), S2 la 120°, S3 la 240°
                s1 = UNGHI_NEUTRU + DIR_S1 * out_y
                s2 = UNGHI_NEUTRU + DIR_S2 * (-0.5 * out_y + 0.866 * out_x)
                s3 = UNGHI_NEUTRU + DIR_S3 * (-0.5 * out_y - 0.866 * out_x)

                # Limitare în intervalul sigur al servomotoarelor
                s1 = int(np.clip(round(s1), UNGHI_MIN, UNGHI_MAX))
                s2 = int(np.clip(round(s2), UNGHI_MIN, UNGHI_MAX))
                s3 = int(np.clip(round(s3), UNGHI_MIN, UNGHI_MAX))

                if (s1, s2, s3) != ultimele_unghiuri:
                    trimite_unghiuri(arduino, s1, s2, s3)
                    ultimele_unghiuri = (s1, s2, s3)

                # Vizualizare pe ecran
                cv2.circle(frame, (int(x), int(y)), int(r), (0, 255, 0), 2)
                cv2.line(frame, (int(x), int(y)), (target_x, target_y), (255, 255, 0), 1)
                cv2.putText(frame, f"Eroare: ({int(err_x)}, {int(err_y)})", (10, 25),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                cv2.putText(frame, f"Servos: {s1}, {s2}, {s3}", (10, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        if not bila_detectata:
            # Dacă bila nu este pe platan, resetăm integrala și revenim la orizontală
            integral_x, integral_y = 0.0, 0.0
            prev_err_x, prev_err_y = 0.0, 0.0
            if ultimele_unghiuri != (UNGHI_NEUTRU, UNGHI_NEUTRU, UNGHI_NEUTRU):
                trimite_unghiuri(arduino, UNGHI_NEUTRU, UNGHI_NEUTRU, UNGHI_NEUTRU)
                ultimele_unghiuri = (UNGHI_NEUTRU, UNGHI_NEUTRU, UNGHI_NEUTRU)
            cv2.putText(frame, "Bila nedetectata - Pozitie neutra (90,90,90)", (10, 25),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)

        cv2.imshow("Ball on Plate - Control", frame)
        cv2.imshow("Mask", mask)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('r'):
            integral_x, integral_y = 0.0, 0.0
            target_x, target_y = 320, 240
            print("PID și țintă resetate.")

finally:
    # Aducem platforma la 90,90,90 înainte de închidere
    trimite_unghiuri(arduino, UNGHI_NEUTRU, UNGHI_NEUTRU, UNGHI_NEUTRU)
    if arduino is not None and arduino.is_open:
        arduino.close()
        print("Port serial închis în siguranță.")
    cap.release()
    cv2.destroyAllWindows()