import cv2

# Înlocuiește cu IP-ul tău de pe ecranul DroidCam + /video la final
# Exemplu: 'http://192.168.1.15:4747/video'
url_camera = 'http://192.168.1.132:4747/video'

# Inițializăm captura video de la adresa respectivă
cap = cv2.VideoCapture(url_camera)

# Verificăm dacă s-a reușit conexiunea la cameră
if not cap.isOpened():
    print("Eroare: Nu m-am putut conecta la DroidCam. Verifică IP-ul și Wi-Fi-ul!")
    exit()

print("Conexiune reușită! Apasă tasta 'q' pentru a închide fereastra.")

# Bucla infinită a programului (aici se va rula PID-ul mai târziu)
while True:
    # Citim cadru cu cadru (o singură imagine la un moment dat)
    ret, frame = cap.read()
    
    # Dacă cadrul a fost citit corect (ret este True)
    if ret:
        # Redimensionăm imaginea opțional (ca să nu ocupe tot ecranul, dacă telefonul filmează 1080p)
        frame = cv2.resize(frame, (640, 480))
        
        # Afișăm imaginea într-o fereastră numită "Ochii Robotului"
        cv2.imshow('Ochii Robotului', frame)
        
    # Așteptăm 1 milisecundă și verificăm dacă ai apăsat tasta 'q'
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break # Ieșim din buclă

# După ce am ieșit din buclă, eliberăm resursele și închidem fereastra
cap.release()
cv2.destroyAllWindows()