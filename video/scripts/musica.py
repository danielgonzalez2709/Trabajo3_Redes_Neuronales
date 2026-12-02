"""Música de fondo del promocional, generada aquí (sin muestras ni obras de terceros, así que no hay licencia que verificar).

Progresión C–G–Am–F a 96 BPM: colchón de acordes, arpegio suave y un pulso leve. Se escribe un WAV estéreo de 44,1 kHz;
`ffmpeg` lo pasa a `public/musica/fondo.m4a` (no se versiona):

    ffmpeg -i fondo.wav -c:a aac -b:a 160k video/public/musica/fondo.m4a

    .venv/Scripts/python video/scripts/musica.py video/public/musica/fondo.wav
"""

from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

SR = 44_100
BPM = 96
DURACION_S = 150.0
SEMILLA = 2026

# (raíz MIDI del bajo, notas MIDI del acorde)
ACORDES = [(48, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69])]


def hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def envolvente(n: int, ataque: float, caida: float) -> np.ndarray:
    t = np.arange(n) / SR
    env = np.minimum(1.0, t / max(ataque, 1e-4))
    return env * np.exp(-t / caida)


def nota(f: float, dur: float, ataque: float, caida: float, armonicos=(1.0, 0.35, 0.12)) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * (k + 1) * t) for k, a in enumerate(armonicos))
    return s * envolvente(n, ataque, caida)


def mezclar(pista: np.ndarray, señal: np.ndarray, inicio: float, ganancia: float) -> None:
    i = int(inicio * SR)
    j = min(len(pista), i + len(señal))
    if i < j:
        pista[i:j] += ganancia * señal[: j - i]


def generar() -> np.ndarray:
    rng = np.random.default_rng(SEMILLA)
    total = int(DURACION_S * SR)
    izq, der = np.zeros(total), np.zeros(total)
    pulso = 60 / BPM
    compas = 4 * pulso
    n_compases = int(np.ceil(DURACION_S / compas))
    for c in range(n_compases):
        t0 = c * compas
        bajo, acorde = ACORDES[c % len(ACORDES)]
        # Colchón: acorde completo, ataque lento, un poco desafinado entre canales para dar anchura.
        for m in acorde:
            mezclar(izq, nota(hz(m - 12) * 0.998, compas + 0.6, 0.5, 3.0), t0, 0.10)
            mezclar(der, nota(hz(m - 12) * 1.002, compas + 0.6, 0.5, 3.0), t0, 0.10)
        mezclar(izq, nota(hz(bajo - 12), compas, 0.02, 1.6, (1.0, 0.2)), t0, 0.22)
        mezclar(der, nota(hz(bajo - 12), compas, 0.02, 1.6, (1.0, 0.2)), t0, 0.22)
        # Arpegio en corcheas desde el compás 4 (la escena 1 es más tranquila).
        if c >= 4:
            secuencia = acorde + [acorde[1] + 12, acorde[2], acorde[1]] + [acorde[0] + 12, acorde[2]]
            for k, m in enumerate(secuencia):
                pan = 0.5 + 0.3 * np.sin(k)
                s = nota(hz(m), pulso, 0.005, 0.35, (1.0, 0.25, 0.05))
                mezclar(izq, s, t0 + k * pulso / 2, 0.07 * (1 - pan) * 2)
                mezclar(der, s, t0 + k * pulso / 2, 0.07 * pan * 2)
        # Pulso leve en cada tiempo desde el compás 8.
        if c >= 8:
            for b in range(4):
                n = int(0.25 * SR)
                t = np.arange(n) / SR
                golpe = np.sin(2 * np.pi * (55 + 60 * np.exp(-t * 30)) * t) * np.exp(-t * 14)
                aire = rng.normal(0, 1, n) * np.exp(-t * 60) * 0.05
                mezclar(izq, golpe + aire, t0 + b * pulso, 0.18)
                mezclar(der, golpe + aire, t0 + b * pulso, 0.18)
    estereo = np.stack([izq, der], axis=1)
    # Entrada y salida suaves.
    t = np.arange(total) / SR
    estereo *= np.clip(t / 2.0, 0, 1)[:, None] * np.clip((DURACION_S - t) / 4.0, 0, 1)[:, None]
    return estereo / np.max(np.abs(estereo)) * 0.89


def main() -> int:
    destino = Path(sys.argv[1])
    destino.parent.mkdir(parents=True, exist_ok=True)
    datos = (generar() * 32767).astype("<i2")
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(datos.tobytes())
    print(destino)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
