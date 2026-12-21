import argparse
import time
from pathlib import Path
from typing import Any

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    FaceLandmarker,
    FaceLandmarkerOptions,
    RunningMode,
)
# import pyautogui

# WIDTH, _ = pyautogui.size()

IRIS_CENTER_LANDMARKS = (468, 473)


def get_camera(camera_index: int = 0) -> cv2.VideoCapture:
    """Open and return a camera, defaulting to the system camera."""
    camera = cv2.VideoCapture(camera_index)
    if not camera.isOpened():
        camera.release()
        raise RuntimeError(f"Unable to open camera at index {camera_index}.")
    return camera


def create_face_landmarker(model_path: Path) -> Any:
    """Create a video-mode face landmarker from a local .task model file."""
    if not model_path.is_file():
        raise FileNotFoundError(f"Face Landmarker model not found: {model_path}")

    options = FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path)),
        running_mode=RunningMode.VIDEO,
        num_faces=2,
        min_face_detection_confidence=0.5,
        min_face_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    return FaceLandmarker.create_from_options(options)


def get_irises(image: np.ndarray, landmarker: Any, timestamp_ms: int) -> list[tuple[int, int]]:
    """Return the pixel coordinates of detected iris centers in a BGR image."""
    if image is None or image.ndim != 3 or image.shape[2] != 3 or image.size == 0:
        raise ValueError("image must be a non-empty BGR image with three channels.")

    height, width = image.shape[:2]
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)
    results = landmarker.detect_for_video(mp_image, timestamp_ms)

    iris_centers = []
    for face in results.face_landmarks:
        for landmark_index in IRIS_CENTER_LANDMARKS:
            landmark = face[landmark_index]
            x = min(max(round(landmark.x * width), 0), width - 1)
            y = min(max(round(landmark.y * height), 0), height - 1)
            iris_centers.append((x, y))

    return iris_centers


def run_camera(model_path: Path, camera_index: int = 0) -> None:
    """Run live iris detection until the user presses q."""
    with create_face_landmarker(model_path) as landmarker:
        camera = get_camera(camera_index)
        try:
            last_timestamp_ms = -1
            while True:
                success, frame = camera.read()
                if not success:
                    raise RuntimeError("Unable to read a frame from the camera.")

                timestamp_ms = max(time.monotonic_ns() // 1_000_000, last_timestamp_ms + 1)
                last_timestamp_ms = timestamp_ms
                irises = get_irises(frame, landmarker, timestamp_ms)
                for x, y in irises:
                    cv2.circle(frame, (x, y), 2, (0, 255, 0), -1)
                if len(irises) == 2: # drawing nose point if two irises are detected.
                    nose_point = (
                        (irises[0][0] + irises[1][0]) // 2, 
                        (irises[0][1] + irises[1][1]) // 2
                    )
                    cv2.circle(frame, nose_point, 2, (255, 0, 0), -1)
                # flipping image
                frame = np.flip(frame, axis=1)
                cv2.imshow("Iris tracking", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
        finally:
            camera.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    MODEL_PATH = Path("eye-tracking/face_landmarker.task")
    run_camera(MODEL_PATH)