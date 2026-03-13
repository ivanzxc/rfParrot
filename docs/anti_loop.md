# Anti-loop

## Problema

Si el sistema retransmite audio y ese mismo audio vuelve a entrar por RX,
puede re-dispararse solo.

Eso genera:
- bucle
- repetición infinita
- “cola” de retransmisiones
- inestabilidad

---

## Medidas mínimas

### 1. Cooldown
Ya existe:

- `cooldown_s`

Evita disparo inmediato tras TX.

### 2. Lockout extra
Conviene agregar un tiempo de bloqueo luego de terminar TX:

- `lockout_after_tx_ms`

### 3. Umbral de rearme
No rearmar hasta que el audio caiga realmente a reposo.

### 4. Separación física
- bajar volumen de retorno
- alejar cables
- mejorar aislamiento

### 5. Mejora pro
Guardar timestamp de fin de TX y no permitir nueva grabación antes de una ventana segura.

---

## Recomendación práctica para este setup

Para empezar:
- subir `cooldown_s` a 3 o 4
- usar `rms_start` un poco más alto
- usar `rms_stop` claramente más bajo
- probar con volumen TX moderado
