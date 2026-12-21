import argparse
import math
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

EYE_CORNER_LANDMARKS = (33, 263)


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


def get_head_poses(
    image: np.ndarray, landmarker: Any, timestamp_ms: int
) -> list[tuple[int, int, float]]:
    """Return each detected head's pixel center and tilt angle in degrees."""
    if image is None or image.ndim != 3 or image.shape[2] != 3 or image.size == 0:
        raise ValueError("image must be a non-empty BGR image with three channels.")

    height, width = image.shape[:2]
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)
    results = landmarker.detect_for_video(mp_image, timestamp_ms)

    head_poses = []
    for face in results.face_landmarks:
        x_coordinates = [landmark.x * width for landmark in face]
        y_coordinates = [landmark.y * height for landmark in face]
        center_x = round((min(x_coordinates) + max(x_coordinates)) / 2)
        center_y = round((min(y_coordinates) + max(y_coordinates)) / 2)
        center_x = min(max(center_x, 0), width - 1)
        center_y = min(max(center_y, 0), height - 1)

        left_eye, right_eye = (face[index] for index in EYE_CORNER_LANDMARKS)
        tilt_degrees = math.degrees(
            math.atan2(
                (right_eye.y - left_eye.y) * height,
                (right_eye.x - left_eye.x) * width,
            ) # measures the ROLL (head tilt, NOT head rotation)
        )
        head_poses.append((center_x, center_y, tilt_degrees))

    return head_poses

def get_current_head_tilt(model_path: Path, camera_index: int = 0):
    """Runs mediapipe model on specific camera index. Gets current head pose"""
    with create_face_landmarker(model_path) as landmarker:
            camera = get_camera(camera_index)
            try:
                last_timestamp_ms = -1
                while True:
                    success, frame = camera.read()
                    if not success:
                        raise RuntimeError("Unable to read a frame from the camera.")
                    frame = cv2.flip(frame, 1)
    
                    timestamp_ms = max(time.monotonic_ns() // 1_000_000, last_timestamp_ms + 1)
                    last_timestamp_ms = timestamp_ms
                    head_pose = get_head_poses(frame, landmarker, timestamp_ms)
                    if len(head_pose) == 1:
                        _, _, tilt_degrees = head_pose
                        return tilt_degrees
                        
            finally:
                camera.release()
                cv2.destroyAllWindows()

def run_camera(model_path: Path, camera_index: int = 0) -> None:
    """Run live head position and tilt tracking until the user presses q."""
    with create_face_landmarker(model_path) as landmarker:
        camera = get_camera(camera_index)
        try:
            last_timestamp_ms = -1
            while True:
                success, frame = camera.read()
                if not success:
                    raise RuntimeError("Unable to read a frame from the camera.")
                frame = cv2.flip(frame, 1)

                timestamp_ms = max(time.monotonic_ns() // 1_000_000, last_timestamp_ms + 1)
                last_timestamp_ms = timestamp_ms
                head_poses = get_head_poses(frame, landmarker, timestamp_ms)

                if head_poses:
                    for x, y, tilt_degrees in head_poses:
                        cv2.circle(frame, (x, y), 5, (0, 255, 0), -1)
                        cv2.putText(
                            frame,
                            f"Head: ({x}, {y}) | Tilt: {tilt_degrees:+.1f} deg",
                            (x + 8, y - 8),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (0, 255, 0),
                            1,
                        )
                    if -25 < tilt_degrees < 25:
                        print("Center")
                    elif tilt_degrees > 25:
                        print("Right")
                    elif tilt_degrees < -25:
                        print("Left")

                cv2.imshow("Head position and tilt tracking", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
        finally:
            camera.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    MODEL_PATH = Path("eye-tracking/face_landmarker.task")
    run_camera(MODEL_PATH)