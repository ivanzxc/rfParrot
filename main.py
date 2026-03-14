#!/usr/bin/env python3
import json
import math
import queue
import re
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
import serial
import sounddevice as sd

CONFIG_PATH = Path("config.json")

MORSE_MAP = {
    "A": ".-",
    "B": "-...",
    "C": "-.-.",
    "D": "-..",
    "E": ".",
    "F": "..-.",
    "G": "--.",
    "H": "....",
    "I": "..",
    "J": ".---",
    "K": "-.-",
    "L": ".-..",
    "M": "--",
    "N": "-.",
    "O": "---",
    "P": ".--.",
    "Q": "--.-",
    "R": ".-.",
    "S": "...",
    "T": "-",
    "U": "..-",
    "V": "...-",
    "W": ".--",
    "X": "-..-",
    "Y": "-.--",
    "Z": "--..",
    "0": "-----",
    "1": ".----",
    "2": "..---",
    "3": "...--",
    "4": "....-",
    "5": ".....",
    "6": "-....",
    "7": "--...",
    "8": "---..",
    "9": "----.",
    ".": ".-.-.-",
    ",": "--..--",
    "?": "..--..",
    "/": "-..-.",
    "-": "-....-",
    "=": "-...-",
    "+": ".-.-.",
    ":": "---...",
    ";": "-.-.-.",
    "(": "-.--.",
    ")": "-.--.-",
    "@": ".--.-.",
}


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        cfg = json.load(f)

    defaults = {
        "port": "/dev/ttyUSB0",
        "baud": 115200,
        "input_device": None,
        "output_device": None,
        "block": 1024,
        "max_rec_s": 18,
        "hang_ms": 500,
        "rms_start": 0.06,
        "rms_stop": 0.03,
        "cooldown_s": 3,
        "ptt_pre_ms": 200,
        "ptt_post_ms": 250,
        "lockout_after_tx_ms": 1200,
        "wav_path": "tmp/rec.wav",
        "morse": False,
        "morse_message": "cq de rfparrot",
        "morse_every": "1m",
        "morse_tone_hz": 700,
        "morse_wpm": 18,
        "morse_wav_path": "tmp/morse.wav",
    }
    merged = defaults | cfg
    Path(merged["wav_path"]).parent.mkdir(parents=True, exist_ok=True)
    Path(merged["morse_wav_path"]).parent.mkdir(parents=True, exist_ok=True)
    return merged


def parse_duration(value) -> float:
    if isinstance(value, (int, float)):
        return float(value)

    s = str(value).strip().lower()
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(ms|s|m|h)?", s)
    if not m:
        raise ValueError(f"Duración inválida: {value!r}")

    amount = float(m.group(1))
    unit = m.group(2) or "s"

    if unit == "ms":
        return amount / 1000.0
    if unit == "s":
        return amount
    if unit == "m":
        return amount * 60.0
    if unit == "h":
        return amount * 3600.0

    raise ValueError(f"Unidad inválida en duración: {value!r}")


def list_devices() -> None:
    print("\nDispositivos de audio:")
    for i, dev in enumerate(sd.query_devices()):
        print(
            f"[{i}] {dev['name']} | in={dev['max_input_channels']} "
            f"| out={dev['max_output_channels']} | sr={dev['default_samplerate']}"
        )


def resolve_input_device(cfg: dict) -> tuple[int, int]:
    if cfg["input_device"] is not None:
        dev = sd.query_devices(cfg["input_device"])
        if dev["max_input_channels"] <= 0:
            raise RuntimeError(f"El dispositivo {cfg['input_device']} no tiene entrada")
        return int(cfg["input_device"]), int(dev["default_samplerate"])

    for i, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] > 0:
            return i, int(dev["default_samplerate"])

    raise RuntimeError("No se encontró ningún dispositivo de entrada")


def play_wav(path: str, output_device: int | None = None) -> None:
    if output_device is None:
        subprocess.run(["aplay", path], check=True)
        return

    with wave.open(path, "rb") as wf:
        channels = wf.getnchannels()
        samplerate = wf.getframerate()
        frames = wf.readframes(wf.getnframes())

    audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    if channels > 1:
        audio = audio.reshape(-1, channels)

    sd.play(audio, samplerate=samplerate, device=output_device)
    sd.wait()


def text_to_morse(text: str) -> str:
    words = []
    for word in text.upper().split():
        letters = []
        for ch in word:
            code = MORSE_MAP.get(ch)
            if code:
                letters.append(code)
        if letters:
            words.append(" ".join(letters))
    return " / ".join(words)


def generate_morse_wav(
    message: str,
    out_wav: str,
    tone_hz: int = 700,
    wpm: int = 18,
    sample_rate: int = 8000,
    amplitude: float = 0.55,
) -> None:
    morse = text_to_morse(message)
    if not morse:
        raise ValueError("El mensaje Morse quedó vacío")

    unit = 1.2 / float(wpm)

    def tone(seconds: float) -> np.ndarray:
        n = int(sample_rate * seconds)
        t = np.arange(n, dtype=np.float32) / sample_rate
        audio = amplitude * np.sin(2 * np.pi * float(tone_hz) * t)

        # fade suave para evitar clicks
        fade_n = min(int(sample_rate * 0.005), max(1, n // 10))
        if fade_n > 0 and n > 2 * fade_n:
            ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
            audio[:fade_n] *= ramp
            audio[-fade_n:] *= ramp[::-1]

        return audio.astype(np.float32)

    def silence(seconds: float) -> np.ndarray:
        n = int(sample_rate * seconds)
        return np.zeros(n, dtype=np.float32)

    parts = []
    words = morse.split(" / ")
    for wi, word in enumerate(words):
        letters = word.split(" ")
        for li, letter in enumerate(letters):
            for si, symbol in enumerate(letter):
                if symbol == ".":
                    parts.append(tone(unit))
                elif symbol == "-":
                    parts.append(tone(unit * 3))

                if si < len(letter) - 1:
                    parts.append(silence(unit))  # entre elementos de la letra

            if li < len(letters) - 1:
                parts.append(silence(unit * 3))  # entre letras

        if wi < len(words) - 1:
            parts.append(silence(unit * 7))  # entre palabras

    audio = np.concatenate(parts) if parts else np.zeros(1, dtype=np.float32)
    audio_i16 = np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_i16.tobytes())


class PTT:
    def __init__(self, port: str, baud: int):
        self.ser = serial.Serial(port, baud, timeout=1)
        time.sleep(2)

    def on(self) -> None:
        self.ser.write(b"1")
        self.ser.flush()

    def off(self) -> None:
        self.ser.write(b"0")
        self.ser.flush()

    def close(self) -> None:
        try:
            self.off()
        finally:
            self.ser.close()


def tx_wav(ptt: PTT, path: str, pre_ms: int, post_ms: int, output_device: int | None) -> None:
    ptt.on()
    time.sleep(pre_ms / 1000.0)
    play_wav(path, output_device=output_device)
    time.sleep(post_ms / 1000.0)
    ptt.off()


def record_until_silence(cfg: dict, out_wav: str, max_wait_s: float | None = None) -> bool:
    dev, sr = resolve_input_device(cfg)
    block = int(cfg["block"])
    max_rec_s = float(cfg["max_rec_s"])
    hang_ms = int(cfg["hang_ms"])
    rms_start = float(cfg["rms_start"])
    rms_stop = float(cfg["rms_stop"])

    if max_wait_s is not None:
        max_rec_s = min(max_rec_s, max_wait_s)

    hang_blocks = max(1, int((hang_ms / 1000.0) * sr / block))
    q: queue.Queue[np.ndarray] = queue.Queue()

    def cb(indata, frames, tinfo, status):
        if status:
            print("audio status:", status)
        q.put(indata.copy())

    started = False
    silence_count = 0
    chunks_i16: list[np.ndarray] = []
    t0 = time.time()
    last_print = 0.0

    with sd.InputStream(
        device=dev,
        channels=1,
        samplerate=sr,
        dtype="float32",
        blocksize=block,
        callback=cb,
    ):
        while True:
            if time.time() - t0 > max_rec_s:
                break

            try:
                chunk = q.get(timeout=0.25)
            except queue.Empty:
                continue

            mono = chunk[:, 0]
            rms = float(np.sqrt(np.mean(mono * mono)))

            now = time.time()
            if now - last_print > 0.5:
                print(f"rms={rms:.4f} started={started}")
                last_print = now

            mono_i16 = np.clip(mono * 32767.0, -32768, 32767).astype(np.int16)

            if not started:
                if rms >= rms_start:
                    started = True
                    chunks_i16.append(mono_i16.copy())
                continue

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


def main() -> None:
    cfg = load_config()
    lockout_after_tx_s = float(cfg.get("lockout_after_tx_ms", 0)) / 1000.0

    morse_enabled = bool(cfg.get("morse", False))
    morse_message = str(cfg.get("morse_message", "cq de rfparrot"))
    morse_every_s = parse_duration(cfg.get("morse_every", "1m"))
    morse_wav_path = str(cfg.get("morse_wav_path", "tmp/morse.wav"))
    morse_tone_hz = int(cfg.get("morse_tone_hz", 700))
    morse_wpm = int(cfg.get("morse_wpm", 18))

    if morse_enabled:
        generate_morse_wav(
            message=morse_message,
            out_wav=morse_wav_path,
            tone_hz=morse_tone_hz,
            wpm=morse_wpm,
        )
        next_morse_at = time.time() + morse_every_s
        print(
            f"Morse habilitado | mensaje='{morse_message}' | "
            f"cada={morse_every_s:.1f}s | tono={morse_tone_hz}Hz | wpm={morse_wpm}"
        )
    else:
        next_morse_at = None
        print("Morse deshabilitado")

    print("rfParrot iniciado")
    list_devices()

    ptt = PTT(cfg["port"], int(cfg["baud"]))
    try:
        while True:
            now = time.time()

            if morse_enabled and next_morse_at is not None:
                remaining_to_morse = max(0.1, next_morse_at - now)
                max_wait_s = min(float(cfg["max_rec_s"]), remaining_to_morse)
            else:
                max_wait_s = float(cfg["max_rec_s"])

            print("\nIDLE: esperando voz...")
            ok = record_until_silence(cfg, cfg["wav_path"], max_wait_s=max_wait_s)

            if ok:
                print("PLAYBACK: retransmitiendo...")
                tx_wav(
                    ptt,
                    cfg["wav_path"],
                    pre_ms=int(cfg["ptt_pre_ms"]),
                    post_ms=int(cfg["ptt_post_ms"]),
                    output_device=cfg["output_device"],
                )

                if lockout_after_tx_s > 0:
                    print(f"LOCKOUT: {lockout_after_tx_s:.2f}s")
                    time.sleep(lockout_after_tx_s)

                print("COOLDOWN...")
                time.sleep(float(cfg["cooldown_s"]))
                continue

            # No hubo voz. Evaluar beacon Morse.
            now = time.time()
            if morse_enabled and next_morse_at is not None and now >= next_morse_at:
                print(f"MORSE: transmitiendo '{morse_message}'")
                tx_wav(
                    ptt,
                    morse_wav_path,
                    pre_ms=int(cfg["ptt_pre_ms"]),
                    post_ms=int(cfg["ptt_post_ms"]),
                    output_device=cfg["output_device"],
                )

                if lockout_after_tx_s > 0:
                    print(f"LOCKOUT: {lockout_after_tx_s:.2f}s")
                    time.sleep(lockout_after_tx_s)

                print("COOLDOWN...")
                time.sleep(float(cfg["cooldown_s"]))
                next_morse_at = time.time() + morse_every_s

    finally:
        ptt.close()


if __name__ == "__main__":
    main()