"""Prueba la lógica sin cámara, con movimientos simulados. Ejecuta: python test_analizadores.py"""
import math

from analizadores import AnalizadorAlineacion, AnalizadorBrazos, AnalizadorRitmo
from simulacion import Simulacion


def simular(cpm, segundos=20, fps=30, largo=300, amplitud_rel=0.10, codo_recto=True):
    sim = Simulacion([AnalizadorRitmo(), AnalizadorBrazos(), AnalizadorAlineacion()])
    f = cpm / 60
    for i in range(int(segundos * fps)):
        t = i / fps
        y = 200 + amplitud_rel * largo / 2 * math.sin(2 * math.pi * f * t)
        codo_x = 400 if codo_recto else 440
        puntos = {"hombro": (400, y), "codo": (codo_x, y + largo / 2),
                  "muneca": (400, y + largo)}
        res = sim.procesar(puntos, t)
    return sim, res


for cpm, esperado in [(110, "Ritmo correcto"), (80, "Mas rapido"), (150, "Mas lento")]:
    sim, res = simular(cpm)
    r = next(x for x in res if x.nombre == "Ritmo")
    print(f"{cpm} cpm -> medido {r.valor:.0f}, mensaje: {r.mensaje}")
    assert r.mensaje == esperado and abs(r.valor - cpm) < 6

_, res = simular(110, codo_recto=False)
b = next(x for x in res if x.nombre == "Brazos")
print("codo doblado ->", b.mensaje, f"{b.valor:.0f} grados")
assert b.ok is False
sim, _ = simular(110, amplitud_rel=0.01)
print("movimiento minimo (ruido) -> compresiones:", sim.ritmo.total)
assert sim.ritmo.total == 0
print("OK: todas las pruebas pasaron")

# Compresiones válidas vs. con mala postura
sim, _ = simular(110)
print(f"postura buena -> validas {sim.validas}, invalidas {sim.invalidas}")
assert sim.validas == sim.ritmo.total > 0 and sim.invalidas == 0
sim, _ = simular(110, codo_recto=False)
print(f"codo doblado -> validas {sim.validas}, invalidas {sim.invalidas}")
assert sim.validas == 0 and sim.invalidas > 0
print("OK: clasificacion de compresiones validas")
