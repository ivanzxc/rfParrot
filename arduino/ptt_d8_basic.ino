// rfParrot - PTT básico para Arduino UNO
// Setup real de Iván:
// - Arduino UNO
// - PTT en D8
// - EM400 con PTT activo a masa
//
// OJO:
// Este sketch refleja el montaje ACTUAL.
// Si el sentido lógico de TX está invertido, cambiar HIGH/LOW en setPTT().

const int PTT_PIN = 8;

void setPTT(bool on) {
  if (on) {
    digitalWrite(PTT_PIN, HIGH);  // ajustar si tu cableado real necesita LOW
  } else {
    digitalWrite(PTT_PIN, LOW);
  }
}

void setup() {
  pinMode(PTT_PIN, OUTPUT);
  setPTT(false);
  Serial.begin(115200);
}

void loop() {
  if (!Serial.available()) return;

  char c = Serial.read();

  if (c == '1') {
    setPTT(true);
  } else if (c == '0') {
    setPTT(false);
  }
}
