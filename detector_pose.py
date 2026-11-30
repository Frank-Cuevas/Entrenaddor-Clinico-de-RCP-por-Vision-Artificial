"""Envuelve MediaPipe Pose y devuelve los puntos anatómicos clave para RCP."""
import cv2
import mediapipe as mp

_P = mp.solutions.pose.PoseLandmark
_LADOS = {
    "izquierdo": (_P.LEFT_HIP, _P.LEFT_SHOULDER, _P.LEFT_ELBOW, _P.LEFT_WRIST),
    "derecho": (_P.RIGHT_HIP, _P.RIGHT_SHOULDER, _P.RIGHT_ELBOW, _P.RIGHT_WRIST),
}


class DetectorPose:
    def __init__(self, lado="auto"):
        self._lado = lado
        self._pose = mp.solutions.pose.Pose(
            model_complexity=1, min_detection_confidence=0.5,
            min_tracking_confidence=0.5)

    def detectar(self, frame_bgr):
        """Devuelve {'hombro', 'codo', 'muneca', 'cadera'} o None si no hay persona."""
        h, w = frame_bgr.shape[:2]
        res = self._pose.process(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
        if not res.pose_landmarks:
            return None

        lm = res.pose_landmarks.landmark
        lado = self._lado if self._lado in _LADOS else self._lado_visible(lm)
        ids = _LADOS[lado]

        # Hombro, codo y muñeca son fundamentales para medir la compresión
        ids_brazo = (ids[1], ids[2], ids[3])
        if min(lm[i].visibility for i in ids_brazo) < 0.35:
            return None

        pts = {
            "hombro": (lm[ids[1]].x * w, lm[ids[1]].y * h),
            "codo": (lm[ids[2]].x * w, lm[ids[2]].y * h),
            "muneca": (lm[ids[3]].x * w, lm[ids[3]].y * h),
        }

        # Cadera para análisis de espalda y pivote
        if lm[ids[0]].visibility >= 0.30:
            pts["cadera"] = (lm[ids[0]].x * w, lm[ids[0]].y * h)
        else:
            pts["cadera"] = None

        return pts

    @staticmethod
    def _lado_visible(lm):
        vis = {k: sum(lm[i].visibility for i in ids) for k, ids in _LADOS.items()}
        return max(vis, key=vis.get)

    def cerrar(self):
        self._pose.close()
