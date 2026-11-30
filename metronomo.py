"""Metronomo sonoro para marcar el ritmo de las compresiones (110 BPM)."""
import threading
import time

try:
    import winsound
except ImportError:
    winsound = None


class Metronomo:
    def __init__(self, bpm=110, frecuencia=1200, duracion_ms=80):
        self._intervalo = 60.0 / bpm
        self._frecuencia = frecuencia
        self._duracion_ms = duracion_ms
        self.bpm = bpm
        self._sonando = threading.Event()
        self._cerrado = False
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()

    @property
    def disponible(self):
        return winsound is not None

    @property
    def activo(self):
        return self._sonando.is_set()

    def alternar(self):
        if not self.disponible:
            return
        if self.activo:
            self.detener()
        else:
            self.iniciar()

    def iniciar(self):
        """Inicia el pulso sonoro."""
        if self.disponible:
            self._sonando.set()

    def detener(self):
        """Detiene inmediatamente el sonido del metrónomo."""
        if self._sonando.is_set():
            self._sonando.clear()

    def cerrar(self):
        self._cerrado = True
        self.detener()

    def _bucle(self):
        siguiente = time.perf_counter()
        while not self._cerrado:
            if not self._sonando.wait(timeout=0.2):
                siguiente = time.perf_counter()
                continue
            ahora = time.perf_counter()
            if ahora >= siguiente:
                try:
                    winsound.Beep(self._frecuencia, self._duracion_ms)
                except Exception:
                    pass
                siguiente += self._intervalo
                if siguiente < ahora:
                    siguiente = ahora + self._intervalo
            else:
                time.sleep(min(0.005, siguiente - ahora))
