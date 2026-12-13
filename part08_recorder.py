import time
import cv2
import mss
import numpy as np
from PyQt6.QtCore import QThread

class SpeedrunScreenRecorder(QThread):
    def __init__(self, output_path: str, fps: int = 60):
        super().__init__()
        self.output_path = output_path
        self.fps = max(15, min(60, fps))
        self.is_recording = True
        self.start_timestamp = 0.0
        self.elapsed_seconds = 0.0

    def run(self):
        self.start_timestamp = time.perf_counter()
        with mss.mss() as sct:
            monitor = sct.monitors[1]
            width = monitor["width"]
            height = monitor["height"]

            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(self.output_path, fourcc, float(self.fps), (width, height))

            frame_interval = 1.0 / self.fps
            while self.is_recording:
                loop_start = time.perf_counter()

                raw_img = np.array(sct.grab(monitor))
                bgr_frame = cv2.cvtColor(raw_img, cv2.COLOR_BGRA2BGR)
                writer.write(bgr_frame)

                self.elapsed_seconds = time.perf_counter() - self.start_timestamp

                spent = time.perf_counter() - loop_start
                if spent < frame_interval:
                    time.sleep(frame_interval - spent)

            writer.release()

    def stop_recording(self) -> float:
        self.is_recording = False
        self.wait()
        return round(self.elapsed_seconds, 2)
