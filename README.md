# rfParrot

Parrot / repetidor simple hecho para **mi setup real**:

- **Arduino UNO**
- **Linux**
- **Motorola EM400**
- **PTT por pin D8**
- **PTT activo a masa**
- **Audio por cables caseros**
- **Entrada/salida de audio desde la PC o adaptador USB**

> Este repo está documentado para **mi montaje actual**, no como interfaz universal para cualquier radio.

---

## 1. Qué hace

El sistema escucha audio desde la PC.  
Cuando detecta voz por encima de un umbral:

1. graba audio a un WAV temporal
2. activa el **PTT** por Arduino
3. reproduce el WAV por la salida de audio elegida
4. desactiva el PTT
5. espera un cooldown
6. vuelve a escuchar

Sirve como:

- parrot básico
- repetidor local simple
- prueba de cadena RX -> PC -> TX
- laboratorio para mejorar lógica anti-loop, filtros y tiempos

---

## 2. Mi hardware real

### Control
- **Arduino UNO**
- pin **D8** = PTT

### Radio
- **Motorola EM400**
- PTT **activo a masa**
- conexión actual de PTT: **directa**

### Audio TX hacia radio
- cable casero desde **RJ45 / conector del micrófono** hacia **miniplug**
- ese miniplug va a la **salida de audio de la PC** o a un **adaptador USB**

### Audio RX hacia PC
- cable casero desde la **parte trasera del EM400**
- entra al **mic in** de la PC o a un **adaptador USB de audio**

### Audio de PC
- puede ser:
  - audio nativo de la PC
  - adaptador USB de audio

---

## 3. Advertencia importante

Mi montaje actual usa **PTT directo desde D8**.

Eso **puede funcionar**, pero no es la forma más robusta ni la más segura para proteger:
- el Arduino
- el radio
- la PC
- las masas compartidas

### Lo recomendable a futuro
Para una versión más robusta:

- transistor NPN u optoacoplador para PTT
- resistencia serie
- mejor aislamiento de audio
- control de masa
- atenuación fija o ajustable de audio TX/RX

Este repo deja documentado **lo que hoy uso**, no necesariamente lo mejor eléctricamente.

---

## 4. Estructura recomendada del repo

```text
rfParrot/
├─ README.md
├─ requirements.txt
├─ .gitignore
├─ config.example.json
├─ main.py
├─ docs/
│  ├─ pinout.md
│  ├─ flujo.md
│  ├─ anti_loop.md
│  └─ troubleshooting.md
└─ arduino/
   └─ ptt_d8_basic.ino
```

---

## 5. Dependencias

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 6. Configuración

Crear archivo local:

```bash
cp config.example.json config.json
```

Editar según tu equipo:

- puerto serie
- baudrate
- input_device
- output_device
- umbrales RMS
- tiempos de PTT
- cooldown
- anti-loop

---

## 7. Ejecución

```bash
mkdir -p tmp
python3 main.py
```

---

## 8. Flujo del sistema

1. Se abre puerto serie hacia Arduino
2. Se listan dispositivos de audio
3. Se escucha la entrada configurada
4. Si RMS supera `rms_start`, empieza grabación
5. Si RMS cae por debajo de `rms_stop` durante `hang_ms`, termina
6. Se guarda `tmp/rec.wav`
7. Se activa PTT
8. Se espera `ptt_pre_ms`
9. Se reproduce WAV
10. Se espera `ptt_post_ms`
11. Se desactiva PTT
12. Se entra en `cooldown_s`
13. Se vuelve al modo espera

---

## 9. Problemas del repo original

El repo original tiene varias limitaciones:

- sin `README.md`
- sin `requirements.txt`
- sin pinout usable
- sin diagrama real del setup
- `.gitignore` incompleto
- `venv/` y `tmp/` visibles en el repo
- `config.json` mezcla config local con repo público
- `sr` aparece en config pero el código toma samplerate del dispositivo
- sin selección clara de dispositivos
- sin anti-loop real
- sin validación fuerte de configuración

---

## 10. Qué corregiría de inmediato

### A. Limpieza del repo
No versionar:
- `venv/`
- `.venv/`
- `tmp/`
- `config.json`
- `*.wav`
- `__pycache__/`

### B. Configuración
Usar:
- `config.example.json` en el repo
- `config.json` local

### C. Audio
Agregar:
- selección explícita de `input_device`
- selección explícita de `output_device`

### D. Anti-loop
Agregar:
- cooldown
- lockout después de TX
- umbral de reentrada
- opción para ignorar audio local demasiado inmediato

### E. Hardware
Documentar exactamente:
- D8 -> PTT
- GND -> GND
- audio TX
- audio RX
- conector usado

---

## 11. Mi criterio sobre el PTT directo

Honestamente:  
**yo lo dejaría como “funciona en mi banco de pruebas”, no como diseño recomendado.**

¿Por qué?

Porque un pin de Arduino manejando una línea externa de radio de forma directa:
- te expone a ruido
- te expone a diferencias de masa
- te expone a errores de cableado
- no te da margen si algo en el radio no está exactamente como suponés

Si más adelante querés robustez, hay que pasar a:
- 2N2222 o similar
- resistencia base
- masa común controlada
- o mejor aún, optoacoplador

---

## 12. Próximas mejoras reales

1. anti-loop por software
2. listado y fijación de dispositivos de audio
3. ganancia de entrada/salida
4. filtro o AGC simple
5. watchdog del puerto serie
6. log de eventos
7. WAVs con timestamp
8. modo beacon / cola de reproducción
9. PTT con transistor
10. aislamiento de audio

---

## 13. Comandos Git útiles

```bash
git rm -r --cached venv tmp
git add .
git commit -m "docs: documenta setup real con Arduino UNO + EM400"
```

Si querés ignorar config local:
```bash
echo "config.json" >> .gitignore
```

---

## 14. Nota final

Este proyecto ya sirve como base de laboratorio.  
Lo que le faltaba no era “magia”, sino **orden, sinceridad técnica y contrato de montaje**.
