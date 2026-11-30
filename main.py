"""Entrenador de RCP con Guía Oficial Animada 2D y Evaluación Postural Integral.

Teclas en entrenamiento:
  S = Iniciar práctica (cuenta regresiva de 5 segundos)
  R = Reiniciar práctica
  M = Activar / Desactivar metrónomo sonoro (110 BPM)
  F = Voltear imagen en espejo
  I = Ver informe de desempeño
  Q o Esc = Salir

Teclas en informe (Dashboard):
  G = Guardar informe (imagen PNG + archivo TXT)
  R = Nueva práctica
  Q o Esc = Salir
"""
import argparse 
import math
import time
import unicodedata
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from detector_pose import DetectorPose
from geometria import angulo, inclinacion_horizontal
from guia_animada import GuiaAnimadaRCP
from dashboard_rcp import DashboardRCP
from informe import Informe
from metronomo import Metronomo
from simulacion import crear_simulacion

VERDE = (70, 220, 100)
ROJO = (60, 60, 230)
AMARILLO = (50, 210, 255)
AZUL_ESPALDA = (220, 150, 60)
GRIS = (180, 190, 205)
BLANCO = (255, 255, 255)

CUENTA_ATRAS = 5
ROTACIONES = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}
ALTO_OBJETIVO = 720
ANCHO_GUIA = 600


def sin_tildes(texto):
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def cargar_fuente_atajos():
    for ruta in ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]:
        try:
            return ImageFont.truetype(ruta, 15)
        except Exception:
            continue
    return ImageFont.load_default()


def dibujar_barra_atajos(pantalla, estado_metro, font_atajos):
    h, w = pantalla.shape[:2]
    y0 = h - 34
    cv2.rectangle(pantalla, (0, y0), (w, h), (18, 22, 28), -1)
    cv2.line(pantalla, (0, y0), (w, y0), (38, 48, 66), 1)

    info_atajos = f"[S] Iniciar  |  [R] Reiniciar  |  [M] Metronomo: {estado_metro}  |  [F] Espejo  |  [I] Ver Informe  |  [Q] Salir"
    if font_atajos:
        try:
            sub_img = Image.fromarray(cv2.cvtColor(pantalla[y0:h, :], cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(sub_img)
            draw.text((20, 8), info_atajos, font=font_atajos, fill=(210, 225, 245))
            pantalla[y0:h, :] = cv2.cvtColor(np.array(sub_img), cv2.COLOR_RGB2BGR)
            return
        except Exception:
            pass

    cv2.putText(pantalla, sin_tildes(info_atajos), (20, h - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.52, (210, 225, 245), 1, cv2.LINE_AA)


def abrir_fuente_video(camara_idx=0, ruta_video=None):
    if ruta_video:
        return cv2.VideoCapture(ruta_video)

    # 1. DirectShow (rápido y estable en Windows)
    cap = cv2.VideoCapture(camara_idx, cv2.CAP_DSHOW)
    if cap.isOpened():
        return cap

    # 2. Backend estándar
    cap = cv2.VideoCapture(camara_idx)
    if cap.isOpened():
        return cap

    # 3. Cámara secundaria (índice 1)
    if camara_idx == 0:
        cap = cv2.VideoCapture(1, cv2.CAP_DSHOW)
        if cap.isOpened():
            return cap
        cap = cv2.VideoCapture(1)
        if cap.isOpened():
            return cap

    return None


class Visor:
    """Renderiza el esqueleto anatómico completo (cadera, hombro, codo, muñeca) y telemetría."""

    def dibujar_esqueleto(self, frame, puntos, brazos_ok=None, ali_ok=None, esp_ok=None):
        p_hombro = tuple(map(int, puntos["hombro"]))
        p_codo = tuple(map(int, puntos["codo"]))
        p_muneca = tuple(map(int, puntos["muneca"]))
        cadera = puntos.get("cadera")

        # 1. Espalda / Torso (Cadera -> Hombro)
        if cadera is not None:
            p_cadera = tuple(map(int, cadera))
            col_esp = VERDE if esp_ok is True else (ROJO if esp_ok is False else AZUL_ESPALDA)
            cv2.line(frame, p_cadera, p_hombro, col_esp, 4, cv2.LINE_AA)
            cv2.circle(frame, p_cadera, 7, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, p_cadera, 4, AZUL_ESPALDA, -1, cv2.LINE_AA)

            ang_esp = inclinacion_horizontal(p_cadera, p_hombro)
            cv2.putText(frame, f"Espalda {ang_esp:.0f} deg", (p_cadera[0] - 80, p_cadera[1] - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, col_esp, 1, cv2.LINE_AA)

        # 2. Brazos (Hombro -> Codo -> Muñeca)
        col_brazos = VERDE if brazos_ok is True else (ROJO if brazos_ok is False else GRIS)
        cv2.line(frame, p_hombro, p_codo, col_brazos, 4, cv2.LINE_AA)
        cv2.line(frame, p_codo, p_muneca, col_brazos, 4, cv2.LINE_AA)

        for pt in (p_hombro, p_codo, p_muneca):
            cv2.circle(frame, pt, 7, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, pt, 4, (0, 165, 255), -1, cv2.LINE_AA)

        ang_codo = angulo(puntos["hombro"], puntos["codo"], puntos["muneca"])
        cv2.putText(frame, f"Codo {ang_codo:.0f} deg", (p_codo[0] + 10, p_codo[1] - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.48, col_brazos, 2, cv2.LINE_AA)

        # 3. Línea plomada vertical de 90°
        col_ali = VERDE if ali_ok is True else (ROJO if ali_ok is False else (120, 120, 120))
        y_fin_linea = max(p_muneca[1] + 20, p_hombro[1] + 160)
        cv2.line(frame, (p_hombro[0], p_hombro[1]), (p_hombro[0], y_fin_linea), col_ali, 1, cv2.LINE_AA)

    def dibujar_hud(self, frame, resultados, simulacion, inicio, ahora):
        h = frame.shape[0]

        if inicio is None:
            self._banner(frame, "Acomodate de perfil y presiona 'S' para iniciar", 40, BLANCO, (30, 40, 55))
        elif ahora < inicio:
            seg = math.ceil(inicio - ahora)
            self._banner(frame, f"Comienza en {seg} segundos...", 45, AMARILLO, (40, 50, 70))
        else:
            y = 35
            for r in resultados:
                color = GRIS if r.ok is None else (VERDE if r.ok else ROJO)
                if r.valor is not None and r.nombre in ("Ritmo", "Brazos", "Espalda"):
                    val_txt = f" ({r.valor:.0f} CPM)" if r.nombre == "Ritmo" else f" ({r.valor:.0f} deg)"
                else:
                    val_txt = ""
                self._tarjeta(frame, f"{r.nombre}: {r.mensaje}{val_txt}", 15, y, color)
                y += 30

            tot = simulacion.ritmo.total
            val = simulacion.validas
            pct = (val / tot * 100) if tot > 0 else 0
            self._tarjeta(frame, f"Compresiones: {tot}  (Validas: {val} - {pct:.0f}%)", 15, y, BLANCO)

            if simulacion.ultima_valida is False and tot > 0:
                self._banner(frame, "CORRIGE POSTURA: Codos rectos y hombros a 90 deg", h - 45, ROJO, (20, 20, 40))

    def _tarjeta(self, frame, texto, x, y, color_texto):
        texto_limpio = sin_tildes(texto)
        (tw, th), _ = cv2.getTextSize(texto_limpio, cv2.FONT_HERSHEY_SIMPLEX, 0.52, 1)
        cv2.rectangle(frame, (x - 6, y - th - 5), (x + tw + 6, y + 5), (20, 26, 36), -1)
        cv2.rectangle(frame, (x - 6, y - th - 5), (x + tw + 6, y + 5), (50, 65, 85), 1)
        cv2.putText(frame, texto_limpio, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.52, color_texto, 1, cv2.LINE_AA)

    def _banner(self, frame, texto, y, color_texto, color_bg):
        texto_limpio = sin_tildes(texto)
        w = frame.shape[1]
        (tw, th), _ = cv2.getTextSize(texto_limpio, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
        x = max(10, (w - tw) // 2)
        cv2.rectangle(frame, (x - 12, y - th - 7), (x + tw + 12, y + 7), color_bg, -1)
        cv2.rectangle(frame, (x - 12, y - th - 7), (x + tw + 12, y + 7), color_texto, 1)
        cv2.putText(frame, texto_limpio, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color_texto, 2, cv2.LINE_AA)


def main():
    ap = argparse.ArgumentParser(description="Entrenador de RCP Clínico con Guía 2D")
    ap.add_argument("--camara", type=int, default=0, help="Índice de la cámara (default: 0)")
    ap.add_argument("--video", help="Archivo de video para pruebas")
    ap.add_argument("--lado", default="auto", choices=["auto", "izquierdo", "derecho"],
                    help="Lado visible de perfil")
    ap.add_argument("--sin-espejo", action="store_true", help="No voltear en espejo")
    ap.add_argument("--girar", type=int, default=0, choices=[0, 90, 180, 270],
                    help="Girar imagen")
    args = ap.parse_args()

    cap = abrir_fuente_video(args.camara, args.video)
    if cap is None or not cap.isOpened():
        print("\nError: No se pudo conectar a la cámara web.")
        print("Asegúrate de que la cámara no esté en uso por otra app (Zoom, Teams, Meet).")
        return

    primer_frame = None
    for _ in range(20):
        ok, primer_frame = cap.read()
        if ok and primer_frame is not None and primer_frame.size > 0:
            break
        time.sleep(0.1)

    if primer_frame is None:
        print("Error: La cámara no está transmitiendo imágenes.")
        cap.release()
        return

    detector = DetectorPose(args.lado)
    visor = Visor()
    metro = Metronomo(bpm=110)
    guia = GuiaAnimadaRCP(cpm=110)
    dashboard = DashboardRCP()
    sim = crear_simulacion()

    espejo = not args.sin_espejo and not args.video
    inicio = 0.0 if args.video else None
    modo = "entrenamiento"
    frame_dashboard = None
    mensaje_guardado_t = None
    fallos_consecutivos = 0

    ventana = "Entrenador RCP - Guia Oficial & Evaluacion"
    cv2.namedWindow(ventana, cv2.WINDOW_NORMAL)
    font_atajos = cargar_fuente_atajos()
    ventana_inicializada = False

    def ir_a_dashboard():
        nonlocal modo, frame_dashboard
        metro.detener()
        modo = "dashboard"
        frame_dashboard = dashboard.generar_imagen(Informe(sim))
        cv2.resizeWindow(ventana, frame_dashboard.shape[1], frame_dashboard.shape[0])

    while True:
        ahora = time.perf_counter()

        if modo == "entrenamiento":
            ok, frame = cap.read()
            if not ok or frame is None:
                fallos_consecutivos += 1
                if fallos_consecutivos > 30:
                    if args.video and sim.ritmo.total > 0:
                        ir_a_dashboard()
                        continue
                    break
                time.sleep(0.02)
                continue
            fallos_consecutivos = 0

            if args.girar:
                frame = cv2.rotate(frame, ROTACIONES[args.girar])
            if espejo:
                frame = cv2.flip(frame, 1)

            t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0 if args.video else ahora
            puntos = detector.detectar(frame)

            orig_h, orig_w = frame.shape[:2]
            nuevo_w = int(orig_w * (ALTO_OBJETIVO / orig_h))
            frame_camara = cv2.resize(frame, (nuevo_w, ALTO_OBJETIVO))

            escala_x = nuevo_w / orig_w
            escala_y = ALTO_OBJETIVO / orig_h

            puntos_escalados = None
            if puntos:
                puntos_escalados = {
                    k: (puntos[k][0] * escala_x, puntos[k][1] * escala_y)
                    if puntos[k] is not None else None
                    for k in puntos
                }

            resultados = []
            en_sesion = inicio is not None and ahora >= inicio
            if puntos_escalados:
                if en_sesion:
                    resultados = sim.procesar(puntos_escalados, t)

                b_ok = next((r.ok for r in resultados if r.nombre == "Brazos"), None)
                a_ok = next((r.ok for r in resultados if r.nombre == "Alineacion"), None)
                e_ok = next((r.ok for r in resultados if r.nombre == "Espalda"), None)
                visor.dibujar_esqueleto(frame_camara, puntos_escalados, b_ok, a_ok, e_ok)
                visor.dibujar_hud(frame_camara, resultados, sim, inicio, ahora)
            else:
                b_ok = a_ok = None
                visor._banner(frame_camara, "Ponte de perfil para ver hombro, codo y muneca",
                              ALTO_OBJETIVO // 2, ROJO, (25, 30, 45))

            datos_telemetria = {
                "activo": en_sesion and sim.ritmo.total > 0,
                "cpm": sim.ritmo.cpm(),
                "brazos_ok": b_ok,
                "alineacion_ok": a_ok,
                "validas": sim.validas,
                "total": sim.ritmo.total
            }

            frame_guia = guia.generar_frame(ANCHO_GUIA, ALTO_OBJETIVO, ahora, datos_telemetria)
            pantalla = np.hstack([frame_camara, frame_guia])

            # Barra inferior de atajos en alta resolución
            estado_metro = f"ON ({metro.bpm} BPM)" if metro.activo else "OFF"
            dibujar_barra_atajos(pantalla, estado_metro, font_atajos)

            if not ventana_inicializada:
                cv2.resizeWindow(ventana, pantalla.shape[1], pantalla.shape[0])
                ventana_inicializada = True

            cv2.imshow(ventana, pantalla)

        elif modo == "dashboard":
            img_mostrar = frame_dashboard.copy()
            if mensaje_guardado_t and ahora - mensaje_guardado_t < 3.0:
                cv2.rectangle(img_mostrar, (25, 720 - 90), (460, 720 - 55), (25, 115, 60), -1)
                cv2.rectangle(img_mostrar, (25, 720 - 90), (460, 720 - 55), (46, 213, 115), 1)
                cv2.putText(img_mostrar, "Informe guardado en informe_rcp.png y .txt!", (35, 720 - 68),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)

            cv2.imshow(ventana, img_mostrar)

        tecla = cv2.waitKey(1) & 0xFF

        if modo == "entrenamiento":
            if tecla in (27, ord("q")):
                if sim.ritmo.total > 0:
                    ir_a_dashboard()
                else:
                    break
            elif tecla == ord("s"):
                sim, inicio = crear_simulacion(), ahora + CUENTA_ATRAS
            elif tecla == ord("r"):
                sim, inicio = crear_simulacion(), None
            elif tecla == ord("m"):
                metro.alternar()
            elif tecla == ord("f"):
                espejo = not espejo
            elif tecla == ord("i"):
                ir_a_dashboard()

        elif modo == "dashboard":
            if tecla in (27, ord("q")):
                break
            elif tecla == ord("r"):
                sim, inicio = crear_simulacion(), None
                modo = "entrenamiento"
                cv2.resizeWindow(ventana, pantalla.shape[1], pantalla.shape[0])
            elif tecla == ord("g"):
                informe = Informe(sim)
                informe.guardar("informe_rcp.txt")
                cv2.imwrite("informe_rcp.png", frame_dashboard)
                mensaje_guardado_t = ahora
                print("Informe guardado en informe_rcp.png e informe_rcp.txt")

    metro.cerrar()
    cap.release()
    detector.cerrar()
    cv2.destroyAllWindows()

    if sim.ritmo.total > 0:
        informe = Informe(sim)
        print("\n" + informe.texto())
        informe.guardar()
        img_final = dashboard.generar_imagen(informe)
        cv2.imwrite("informe_rcp.png", img_final)
    else:
        print("\nSesión finalizada sin compresiones registradas.")


if __name__ == "__main__":
    main()
