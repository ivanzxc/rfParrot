# Troubleshooting

## `ModuleNotFoundError: No module named 'sounddevice'`
Instalar dependencias:

```bash
pip install -r requirements.txt
```

---

## `AttributeError: module 'serial' has no attribute 'Serial'`
Suele pasar si:
- instalaste `serial` en lugar de `pyserial`
- hay un archivo local llamado `serial.py`

Corregir:

```bash
pip uninstall serial pyserial -y
pip install pyserial
```

---

## `Illegal instruction (core dumped)`
Posibles causas:
- wheel incompatible con CPU vieja
- numpy roto
- backend de audio incompatible

Probar:
- otro Python
- reinstalar entorno
- usar adaptador USB de audio
- reinstalar numpy

---

## PTT activa pero el radio no transmite
Revisar:
- si el PTT realmente activa a masa
- continuidad de D8
- GND común
- pinout del cable casero

---

## Transmite pero no sale audio
Revisar:
- salida correcta de audio en la PC
- volumen
- miniplug
- punto de entrada al EM400

---

## La PC escucha pero no detecta voz
Revisar:
- input_device
- ganancia de mic
- umbrales RMS
- si el mic in está saturado o muteado

---

## Se retransmite a sí mismo
Revisar:
- cooldown
- volumen
- cableado
- aislamiento
- posición física de equipos
