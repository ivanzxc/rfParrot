#!/usr/bin/env python3
import json
import queue
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
import serial
import sounddevice as sd

CONFIG_PATH = Path("config.json")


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
    }
    merged = defaults | cfg
    Path(merged["wav_path"]).parent.mkdir(parents=True, exist_ok=True)
    return merged


def list_devices() -> None:
    print("\\nDispositivos de audio:")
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


def record_until_silence(cfg: dict, out_wav: str) -> bool:
    dev, sr = resolve_input_device(cfg)
    block = int(cfg["block"])
    max_rec_s = float(cfg["max_rec_s"])
    hang_ms = int(cfg["hang_ms"])
    rms_start = float(cfg["rms_start"])
    rms_stop = float(cfg["rms_stop"])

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

            chunk = q.get()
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

    print("rfParrot iniciado")
    list_devices()

    ptt = PTT(cfg["port"], int(cfg["baud"]))
    try:
        while True:
            print("\\nIDLE: esperando voz...")
            ok = record_until_silence(cfg, cfg["wav_path"])
            if not ok:
                continue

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
    finally:
        ptt.close()


if __name__ == "__main__":
    main()
