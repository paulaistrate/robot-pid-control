import cv2
import numpy as np

def nimic(x):
    pass

# ===== CAMERA =====
cap = cv2.VideoCapture('http://192.168.1.132:4747/video')

# ===== FEREASTRA HSV =====
cv2.namedWindow("HSV")

cv2.createTrackbar("Hmin","HSV",0,179,nimic)
cv2.createTrackbar("Hmax","HSV",179,179,nimic)
cv2.createTrackbar("Smin","HSV",0,255,nimic)
cv2.createTrackbar("Smax","HSV",255,255,nimic)
cv2.createTrackbar("Vmin","HSV",0,255,nimic)
cv2.createTrackbar("Vmax","HSV",255,255,nimic)

print("Calibrare culoare - ajustați slider-ele")

# ===== LOOP =====
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.resize(frame, (640,480))

    # CITIRE SLIDERE
    hmin = cv2.getTrackbarPos("Hmin","HSV")
    hmax = cv2.getTrackbarPos("Hmax","HSV")
    smin = cv2.getTrackbarPos("Smin","HSV")
    smax = cv2.getTrackbarPos("Smax","HSV")
    vmin = cv2.getTrackbarPos("Vmin","HSV")
    vmax = cv2.getTrackbarPos("Vmax","HSV")

    lower = np.array([hmin, smin, vmin])
    upper = np.array([hmax, smax, vmax])

    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, lower, upper)

    # CURĂȚARE ZGOMOT
    mask = cv2.erode(mask, None, iterations=2)
    mask = cv2.dilate(mask, None, iterations=2)

    # DETECȚIE
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if len(contours) > 0:
        c = max(contours, key=cv2.contourArea)
        ((x, y), r) = cv2.minEnclosingCircle(c)

        if r > 10:
            cv2.circle(frame, (int(x), int(y)), int(r), (0,255,0), 2)

    cv2.imshow("Camera", frame)
    cv2.imshow("Mask", mask)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()

 b