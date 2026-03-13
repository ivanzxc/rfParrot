# Qué cambiaría en el repo original

## 1. Borrar del control de versiones
```bash
git rm -r --cached venv tmp
git rm --cached config.json
```

## 2. Agregar archivos
- README.md
- requirements.txt
- config.example.json
- docs/pinout.md
- docs/anti_loop.md
- docs/troubleshooting.md
- arduino/ptt_d8_basic.ino

## 3. Reemplazar `main.py`
- mantener lógica actual
- agregar selección de dispositivos
- agregar lockout extra post-TX
- limpiar estructura

## 4. No vender humo
Documentarlo como:
- setup personal de Iván
- no interfaz universal
- PTT directo funciona pero no es ideal
