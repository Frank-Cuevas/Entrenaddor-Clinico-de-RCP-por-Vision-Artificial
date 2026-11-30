"""Prueba completa del sistema de entrenamiento, animación e informe."""
import math
import os
import cv2
from analizadores import AnalizadorAlineacion, AnalizadorBrazos, AnalizadorRitmo
from simulacion import Simulacion
from informe import Informe
from dashboard_rcp import DashboardRCP
from guia_animada import GuiaAnimadaRCP

print("Iniciando simulación de 30 segundos de práctica con variaciones...")
sim = Simulacion([AnalizadorRitmo(), AnalizadorBrazos(), AnalizadorAlineacion()])
guia = GuiaAnimadaRCP(cpm=110)

fps = 30
segundos = 30
largo = 300

for i in range(segundos * fps):
    t = i / fps
    cpm_actual = 90 + (20 * min(1.0, t / 15.0))
    f = cpm_actual / 60.0
    y = 200 + 0.10 * largo / 2 * math.sin(2 * math.pi * f * t)

    # Introducir codo doblado en un tramo (segundo 10 al 14)
    codo_recto = not (10.0 <= t <= 14.0)
    codo_x = 400 if codo_recto else 445

    # Introducir desvío de alineación (segundo 20 al 23)
    desvio_hombro = 400 if not (20.0 <= t <= 23.0) else 480

    puntos = {
        "hombro": (desvio_hombro, y),
        "codo": (codo_x, y + largo / 2),
        "muneca": (400, y + largo)
    }

    res = sim.procesar(puntos, t)

    if i % fps == 0:
        telemetria = {
            "activo": True,
            "cpm": sim.ritmo.cpm(),
            "brazos_ok": next((r.ok for r in res if r.nombre == "Brazos"), None),
            "alineacion_ok": next((r.ok for r in res if r.nombre == "Alineacion"), None),
            "validas": sim.validas,
            "total": sim.ritmo.total
        }
        _ = guia.generar_frame(520, 500, t, telemetria)

informe = Informe(sim)
dashboard = DashboardRCP()
img_dash = dashboard.generar_imagen(informe)

# Guardar solo en scratch para no sobreescribir el informe real del usuario
os.makedirs("scratch", exist_ok=True)
cv2.imwrite("scratch/test_informe_rcp.png", img_dash)
informe.guardar("scratch/test_informe_rcp.txt")

datos = informe.datos()
assert os.path.exists("scratch/test_informe_rcp.png")
assert os.path.exists("scratch/test_informe_rcp.txt")
assert datos["total_compresiones"] > 0
assert datos["puntuacion"] > 0

print("¡Prueba completa superada exitosamente (guardado en scratch/)!")
