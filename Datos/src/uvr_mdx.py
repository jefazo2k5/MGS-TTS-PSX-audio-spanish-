"""Ejecución estéreo del modelo ONNX Inst HQ 5 de UVR MDX-Net a 44.100 Hz.

La ventana y la compensación del modelo provienen de los catálogos de UVR
(v5.6 y v6.0.3). Este módulo es independiente de la interfaz de UVR.
"""
from pathlib import Path
import hashlib
import os
from threading import Lock

import numpy as np
from scipy import fft
from scipy.signal.windows import hann


_BASE = "https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/"
MODELOS = {
    "inst": {
        "nombre": "UVR-MDX-NET-Inst_HQ_5.onnx",
        "sha256": "811cb24095d865763752310848b7ec86aeede0626cb05749ab35350e46897000",
        "bytes": 59074342,
        "url": _BASE + "UVR-MDX-NET-Inst_HQ_5.onnx",
        "n_fft": 5120, "bins": 2560, "compensacion": 1.01,
    },
}
_HOP = 1024
_T = 256
_N = _HOP * (_T - 1)


class Modelo:
    """Modelo(path, clave, hilos). La clave 'inst' devuelve el fondo."""

    def __init__(self, path, clave, hilos=2):
        import onnxruntime as ort

        self.clave = clave
        datos = MODELOS[clave]
        self.bins = datos["bins"]
        ruta = Path(path)
        if ruta.is_dir():
            ruta = ruta / datos["nombre"]
        with ruta.open("rb") as f:
            if ruta.stat().st_size != datos["bytes"] or hashlib.file_digest(f, "sha256").hexdigest() != datos["sha256"]:
                raise ValueError(f"El archivo de UVR no coincide con {datos['nombre']}.")
        self._ruta = str(ruta.resolve())
        self._hilos = max(1, int(hilos))
        self._bloqueo = Lock()
        usar_dml = os.environ.get("MGS_UVR_CPU", "").strip() != "1" and "DmlExecutionProvider" in ort.get_available_providers()
        if usar_dml:
            try:
                self._abrir(True)
            except Exception as exc:
                print(f"UVR · DirectML no pudo abrir {clave} ({type(exc).__name__}). Se usará CPU.", flush=True)
                usar_dml = False
        if not usar_dml:
            self._abrir(False)
        self.compensacion = datos["compensacion"]
        self.n_fft = datos["n_fft"]
        self.borde = self.n_fft // 2
        self.ventana = hann(self.n_fft, sym=False).astype(np.float32)
        self._indices = np.arange(_T) * _HOP
        self._zona = slice(self.borde, self.borde + _N)
        energia = np.zeros(_N + self.n_fft, np.float32)
        potencia = self.ventana ** 2
        for inicio in self._indices:
            energia[inicio:inicio + self.n_fft] += potencia
        self._escala = 1.0 / energia[self._zona]
        self._mezcla = np.hanning(_N).astype(np.float32)

    def _abrir(self, directml):
        import onnxruntime as ort

        ses = ort.SessionOptions()
        ses.inter_op_num_threads = 1
        ses.intra_op_num_threads = self._hilos
        ses.add_session_config_entry("session.intra_op.allow_spinning", "0")
        proveedores = ["CPUExecutionProvider"]
        if directml:
            ses.enable_mem_pattern = False
            ses.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            proveedores.insert(0, "DmlExecutionProvider")
        red = ort.InferenceSession(self._ruta, sess_options=ses, providers=proveedores)
        # Repetir ambas polaridades si falla una de ellas.
        red.disable_fallback()
        entrada, = red.get_inputs()
        salida, = red.get_outputs()
        if entrada.shape[1:] != [4, self.bins, _T] or salida.shape[1:] != entrada.shape[1:]:
            raise ValueError("Dimensiones del modelo ONNX no compatibles con UVR MDX-Net.")
        self.entrada = entrada.name
        self.onnx = red
        self.dispositivo = "DirectML" if "DmlExecutionProvider" in red.get_providers() else "CPU"

    def _analisis(self, audio):
        # STFT centrada con extensión por reflexión. Cada canal se representa
        # con dos planos consecutivos que contienen su parte real e imaginaria.
        x = np.pad(audio.T, ((0, 0), (self.borde, self.borde)), mode="reflect")
        ventanas = np.lib.stride_tricks.sliding_window_view(x, self.n_fft, axis=-1)[:, ::_HOP]
        complejo = fft.rfft(ventanas * self.ventana, axis=-1, workers=1)[:, :, :self.bins].transpose(0, 2, 1)
        redes = np.empty((1, 4, self.bins, _T), dtype=np.float32)
        redes[0, ::2] = complejo.real
        redes[0, 1::2] = complejo.imag
        redes[:, :, :3] = 0.0
        return redes

    def _sintesis(self, redes):
        # irfft completa con ceros las frecuencias que la red no predice.
        espectro = np.empty((2, _T, self.bins), np.complex64)
        espectro.real = redes[0, ::2].transpose(0, 2, 1)
        espectro.imag = redes[0, 1::2].transpose(0, 2, 1)
        partes = fft.irfft(espectro, n=self.n_fft, axis=-1, workers=1)
        partes *= self.ventana
        z = np.zeros((2, _N + self.n_fft), dtype=np.float32)
        for t, inicio in enumerate(self._indices):
            z[:, inicio:inicio + self.n_fft] += partes[:, t, :]
        return (z[:, self._zona] * self._escala).T

    def _predecir(self, planos, denoise):
        pred = self.onnx.run(None, {self.entrada: planos})[0]
        if denoise:
            # Inferencia con ambas polaridades para cancelar parte del ruido.
            pred -= self.onnx.run(None, {self.entrada: -planos})[0]
            pred *= 0.5
        if not np.isfinite(pred).all():
            raise ValueError("El modelo UVR devolvió un espectro no finito.")
        audio = self._sintesis(pred)
        if not np.isfinite(audio).all():
            raise ValueError("El modelo UVR devolvió muestras no finitas.")
        return audio

    def _ventana(self, audio, denoise):
        planos = self._analisis(audio)
        # DirectML admite una sola inferencia simultánea por sesión.
        with self._bloqueo:
            try:
                return self._predecir(planos, denoise)
            except Exception as exc:
                if self.dispositivo != "DirectML":
                    raise
                print(f"UVR · Fallo de DirectML en {self.clave} ({type(exc).__name__}). Se repetirá en CPU.", flush=True)
            self.onnx = None
            self._abrir(False)
            return self._predecir(planos, denoise)

    def primaria(self, x, denoise=False, overlap=None, zonas=None, pcm16=False):
        """Estima la pista principal y aplica solo la compensación del modelo."""
        x = np.asarray(x, dtype=np.float32)
        if x.ndim != 2 or x.shape[1] != 2 or not np.isfinite(x).all():
            raise ValueError("Se necesita audio estéreo finito (N, 2) a 44.100 Hz.")
        if overlap is not None and not 0 <= overlap <= 0.95:
            raise ValueError("Solapamiento fuera del intervalo [0, 0.95].")
        n = len(x)
        if not n:
            return x.copy()
        # El solapamiento «Default» de UVR usa el ancho de la FFT.
        salto = _N - self.n_fft if overlap is None else int(_N * (1.0 - overlap))
        utiles = _N - self.n_fft
        virtual = n + self.n_fft + (utiles - n % utiles)
        salida = np.zeros_like(x, order="C")
        peso = np.zeros(n, dtype=np.float32)
        tramo = np.zeros((_N, 2), dtype=np.float32)
        for inicio in range(-self.borde, n, salto):
            a = max(inicio, 0)
            b = min(inicio + _N, n)
            local = slice(a - inicio, b - inicio)
            actual = min(_N, virtual - self.borde - inicio)
            if overlap == 0:
                w = 1.0
            elif actual == _N:
                w = self._mezcla[local, None]
            else:
                w = np.hanning(actual).astype(np.float32)[local, None]
            peso[a:b] += w[:, 0] if overlap != 0 else 1.0
            # El reloj empieza en la muestra 0 de la escena, incluso al
            # procesar solo un diálogo. Se omiten ventanas completamente ajenas.
            if zonas is not None and not any(i < b and j > a for i,j in zonas):
                continue
            if not np.any(x[a:b]):
                continue
            tramo.fill(0.0)
            if pcm16:
                # Igualar el PCM16 de entrada de la extracción original de DVD.
                # La estimación, los fundidos y la mezcla continúan en float32.
                tramo[local] = np.clip(np.rint(x[a:b]*32768.), -32768., 32767.)/32768.
            else:
                tramo[local] = x[a:b]
            salida[a:b] += self._ventana(tramo, denoise)[local] * w
        if not np.all(peso > 0):
            raise ValueError("Hay muestras sin cubrir en el solapamiento MDX.")
        salida /= peso[:, None]
        salida *= self.compensacion
        if not np.isfinite(salida).all():
            raise ValueError("El separador UVR produjo una señal no válida.")
        return salida
