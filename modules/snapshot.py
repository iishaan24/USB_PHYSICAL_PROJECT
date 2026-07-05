"""
snapshot.py
Captures a webcam snapshot (used for intruder detection when a wrong
password is entered) using OpenCV, and stores it in the intruders/
folder with a Date_Time.jpg filename.
"""

import os
from datetime import datetime

try:
    import cv2
except ImportError:
    cv2 = None

from modules.logger import log_event

INTRUDER_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "intruders")

if not os.path.exists(INTRUDER_DIR):
    os.makedirs(INTRUDER_DIR)


def capture_intruder_snapshot(username="unknown"):
    """
    Attempt to capture a single frame from the default webcam.
    Returns the saved file path, or None if capture failed / no camera
    is available.
    """
    if cv2 is None:
        log_event("Snapshot Error", "OpenCV not available; cannot capture snapshot.", username=username)
        return None

    filename = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".jpg"
    filepath = os.path.join(INTRUDER_DIR, filename)

    cam = None
    try:
        cam = cv2.VideoCapture(0)
        if not cam.isOpened():
            log_event("Snapshot Error", "No webcam detected.", username=username)
            return None

        # Warm up the camera for a couple of frames for better exposure
        for _ in range(5):
            cam.read()

        ret, frame = cam.read()
        if not ret:
            log_event("Snapshot Error", "Failed to read frame from webcam.", username=username)
            return None

        cv2.imwrite(filepath, frame)
        log_event("Snapshot Taken", "Intruder snapshot saved: %s" % filepath, username=username)
        return filepath

    except Exception as e:
        log_event("Snapshot Error", "Exception during snapshot capture: %s" % e, username=username)
        return None

    finally:
        if cam is not None:
            cam.release()
