import time
from pathlib import Path
import numpy as np

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    FaceLandmarker,
    FaceLandmarkerOptions,
    FaceLandmarksConnections,
    RunningMode,
)


MODEL_PATH = Path("eye-tracking/face_landmarker.task")

face_landmarker = FaceLandmarker.create_from_options( 
    FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=RunningMode.VIDEO, # used for running video
        num_faces=1, # detects only one face
        output_face_blendshapes=True,
        output_facial_transformation_matrixes=True # outputs facial transformation matrices
    )
)

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise RuntimeError("Unable to open the camera")

last_timestamp_ms = -1


def draw_face_mesh(image: cv2.Mat, face_landmarks, connections, color=(255, 255, 255), thickness=1) -> None:
    """
    FOR VISUALIZATION: Draws face mesh onto person's face
    """
    height, width = image.shape[:2]
    points = [
        (round(landmark.x * width), round(landmark.y * height)) for landmark in face_landmarks
    ]

    for connection in connections:
        start = points[connection.start]
        end = points[connection.end]
        cv2.line(image, start, end, color, thickness)
    
def get_angle_of_head (image: cv2.Mat, landmarker) -> float:
    """
    Given an image and a face landmarker, return the angle of the head 
    Head rotated left = positive 
    Head rotated right = negative
    """
    
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)

    last_timestamp_ms = -1
    timestamp_ms = max(
        time.monotonic_ns() // 1_000_000,
        last_timestamp_ms + 1,
    )
    last_timestamp_ms = timestamp_ms
    
    results = landmarker.detect_for_video(mp_image, timestamp_ms)

    if len(results.face_landmarks) > 0:
        face = results.face_landmarks[0]
        rotation_matrix = results.facial_transformation_matrixes[0]
        angle_res = np.rad2deg(np.arccos(rotation_matrix[0][2])) - 90
        return angle_res
    return None

if __name__ == '__main__':
    while True:
        success, image = cap.read()
        if not success:
            continue

        image = cv2.flip(image, 1)
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_image,
        )

        timestamp_ms = max(
            time.monotonic_ns() // 1_000_000,
            last_timestamp_ms + 1,
        )
        last_timestamp_ms = timestamp_ms

        results = face_landmarker.detect_for_video(mp_image, timestamp_ms)
        for face in results.face_landmarks:
            draw_face_mesh(
                image,
                face,
                FaceLandmarksConnections.FACE_LANDMARKS_TESSELATION,
                thickness=1,
            )
            draw_face_mesh(
                image,
                face,
                FaceLandmarksConnections.FACE_LANDMARKS_CONTOURS,
                thickness=1,
            )
            print(f"========================\nROTATION MATRIX: \n{results.facial_transformation_matrixes} \n===================")
            print(f"ANGLE: {get_angle_of_head(image, landmarker=face_landmarker)}")
        cv2.imshow("MediaPipe Face Mesh", image)
        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()