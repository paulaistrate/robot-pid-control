import serial
import time

# PUNE PORTUL TĂU AICI (cu litere mari, între ghilimele)
port_arduino = 'COM4' 

try:
    print(f"Se conectează la {port_arduino}...")
    # 115200 este viteza de comunicare pe care am setat-o și în Arduino
    arduino = serial.Serial(port_arduino, 115200, timeout=1)
    
    # Placa Arduino se resetează automat când deschidem portul, așa că o lăsăm 2 secunde să se trezească
    time.sleep(2) 
    print("Conexiune stabilită! Platforma ar trebui să se alinieze la 90 de grade.")
    
    while True:
        # Programul se oprește aici și așteaptă să scrii tu ceva
        comanda = input("Introdu 3 unghiuri (ex: 70,90,110) sau 'q' pentru ieșire: ")
        
        if comanda.lower() == 'q':
            break
            
        # Adăugăm \n la final ca Arduino să știe unde se termină comanda
        mesaj_de_trimis = comanda + '\n'
        
        # Trimitem textul prin cablul USB către placă
        arduino.write(mesaj_de_trimis.encode('utf-8'))
        print(f"Am trimis către motoare: {comanda}")
        
except Exception as e:
    print(f"Eroare: {e}")
    print("Verifică dacă ai scris portul COM corect și dacă Serial Monitor din Arduino este închis de tot!")
finally:
    # La final, eliberăm portul USB
    if 'arduino' in locals() and arduino.is_open:
        arduino.close()
        print("Conexiune USB închisă în siguranță.")