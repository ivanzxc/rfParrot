# Pinout real del setup de Iván

## Hardware confirmado

- **Arduino UNO**
- **Motorola EM400**
- **PTT por pin D8**
- **PTT activo a masa**
- **PTT conectado directo**
- **Audio TX por cable casero RJ45 -> miniplug -> PC**
- **Audio RX desde parte trasera del EM400 -> mic in de PC**

---

## Resumen rápido

| Señal | Desde | Hacia | Estado |
|---|---|---|---|
| PTT | Arduino D8 | línea PTT del EM400 | confirmado |
| GND | Arduino GND | GND del EM400 | confirmado |
| Audio TX | salida audio PC | entrada audio del cable casero al EM400 | confirmado |
| Audio RX | salida trasera EM400 | mic in de PC / adaptador USB | confirmado |

---

## Pinout mínimo operativo

### Arduino UNO
- **D8** -> PTT del radio
- **GND** -> GND del radio
- USB -> PC

### EM400
- línea de **PTT**
- línea de **GND**
- línea de **audio TX** desde la PC
- línea de **audio RX** hacia la PC

---

## Esquema lógico simple

```text
PC RX chain
===========

EM400 salida trasera audio RX
    |
    +----> cable casero
               |
               +----> mic input PC / USB audio adapter


PC TX chain
===========

PC salida audio / USB adapter
    |
    +----> miniplug
               |
               +----> cable casero hacia RJ45 / mic del EM400


PTT
===

Arduino UNO
  D8  --------------------> PTT EM400
  GND --------------------> GND EM400
  USB --------------------> PC
```

---

## Importante sobre PTT

En este setup:
- el **PTT activa a masa**
- el **pin D8 se usa directo**

Eso significa que el sketch pone D8 en:
- LOW = PTT OFF
- HIGH o LOW según tu cableado real

### Ojo
Como el PTT “activa a masa”, hay que verificar si el Arduino:
- está hundiendo la línea a GND
- o la está llevando a un estado que indirectamente genera masa

No documentes “HIGH = TX” como verdad universal sin medirlo.

---

## Riesgos del montaje directo

Este montaje puede funcionar, pero tiene riesgos:

- ruido de masa
- falsos disparos
- daño por cableado erróneo
- diferencia de potencial entre equipos
- comportamiento no previsto del puerto del radio

---

## Versión recomendada a futuro

```text
Arduino D8
   |
 [1k]
   |
 Base 2N2222
 Emisor -> GND
 Colector -> PTT EM400
 GND Arduino -> GND EM400
```

Eso separa mejor al pin del Arduino de la línea del radio.

---

## Audio RX hacia PC

Tu RX entra al **mic in** de la PC.  
Eso puede saturar o colorear mucho la señal.

### Mejoras futuras
- usar adaptador USB de audio
- usar line-in si tenés
- agregar atenuación si la señal viene fuerte
- usar transformador de audio si aparece zumbido

---

## Audio TX hacia radio

Tu TX sale desde la PC y entra por cable casero al EM400.

### Mejoras futuras
- capacitor de acople
- potenciómetro o divisor resistivo
- control fijo de nivel
- ajuste por software del volumen de reproducción

---

## Qué medir si algo falla

### PTT no transmite
- continuidad D8 -> cable -> PTT
- continuidad GND común
- si el EM400 realmente activa a masa en esa línea

### TX sin audio
- salida de PC correcta
- volumen de salida
- cable miniplug
- punto correcto del conector RJ45

### RX muy fuerte o distorsionado
- volumen del EM400
- entrada de mic de la PC
- usar un adaptador USB aparte
