#!/usr/bin/env python3
import json, time, queue, wave, subprocess
import numpy as np
import sounddevice as sd
import serial

CFG = json.load(open("config.json", "r", encoding="utf-8"))

# Arduino serial
PORT = CFG.get("port", "/dev/ttyUSB0")
BAUD = int(CFG.get("baud", 115200))

# Intentamos built-in mic + output (ajustá si cambia)
# sd.default.device = (0, 1)

def play_wav(path: str):
    subprocess.run(["aplay", path], check=True)

class PTT:
    def __init__(self, port: str, baud: int):
        self.ser = serial.Serial(port, baud, timeout=1)
        time.sleep(2)  # reset Arduino

    def on(self):
        self.ser.write(b"1"); self.ser.flush()

    def off(self):
        self.ser.write(b"0"); self.ser.flush()

    def close(self):
        try:
            self.off()
        finally:
            self.ser.close()

def tx_wav(ptt: PTT, path: str, pre_ms: int, post_ms: int):
    ptt.on()
    time.sleep(pre_ms / 1000.0)
    play_wav(path)
    time.sleep(post_ms / 1000.0)
    ptt.off()

def pick_input_device():
    for i, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] > 0:
            print("INPUT:", i, dev["name"],
                  "max_in:", dev["max_input_channels"],
                  "sr:", dev["default_samplerate"])
            return i, int(dev["default_samplerate"])
    raise RuntimeError("No se encontró ningún dispositivo de entrada")


def record_until_silence(out_wav: str) -> bool:
    dev, sr = pick_input_device()
    block = int(CFG.get("block", 1024))

    max_rec_s = float(CFG.get("max_rec_s", 8))
    hang_ms = int(CFG.get("hang_ms", 500))
    rms_start = float(CFG.get("rms_start", 0.02))  # float32 RMS (0..1)
    rms_stop  = float(CFG.get("rms_stop", 0.01))   # float32 RMS (0..1)

    # hang en bloques
    hang_blocks = max(1, int((hang_ms / 1000.0) * sr / block))

    q: "queue.Queue[np.ndarray]" = queue.Queue()

    def cb(indata, frames, tinfo, status):
        q.put(indata.copy())

    started = False
    silence_count = 0
    chunks_i16 = []
    t0 = time.time()
    last_print = 0.0

    # float32 evita issues de drivers; grabamos 1 canal siempre
    with sd.InputStream(device=dev, channels=1, samplerate=sr, dtype="float32",
                        blocksize=block, callback=cb):
        while True:
            if time.time() - t0 > max_rec_s:
                break

            chunk = q.get()          # shape (block,1)
            mono = chunk[:, 0]       # float32

            rms = float(np.sqrt(np.mean(mono * mono)))
            now = time.time()
            if now - last_print > 0.5:
                print("rms", round(rms, 4), "started", started)
                last_print = now

            if not started:
                if rms >= rms_start:
                    started = True
                    # convertimos a int16 para guardar
                    mono_i16 = np.clip(mono * 32767.0, -32768, 32767).astype(np.int16)
                    chunks_i16.append(mono_i16.copy())
                continue

            # ya grabando
            mono_i16 = np.clip(mono * 32767.0, -32768, 32767).astype(np.int16)
            chunks_i16.append(mono_i16.copy())

            if rms < rms_stop:
                silence_count += 1
            else:
                silence_count = 0

            if silence_count >= hang_blocks:
                break

    if not started or not chunks_i16:
        return False

    audio = np.concatenate(chunks_i16).astype(np.int16)

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(audio.tobytes())

    return True

def main():
    pre_ms = int(CFG.get("ptt_pre_ms", 250))
    post_ms = int(CFG.get("ptt_post_ms", 200))
    cooldown_s = float(CFG.get("cooldown_s", 2))

    ptt = PTT(PORT, BAUD)
    try:
        while True:
            print("\nIDLE: esperando voz...")
            ok = record_until_silence("tmp/rec.wav")
            if not ok:
                continue

            print("PLAYBACK: repitiendo...")
            tx_wav(ptt, "tmp/rec.wav", pre_ms=pre_ms, post_ms=post_ms)

            print("COOLDOWN...")
            time.sleep(cooldown_s)
    finally:
        ptt.close()

if __name__ == "__main__":
    main()
