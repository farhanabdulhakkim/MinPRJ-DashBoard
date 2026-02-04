import cv2
import os

def extract_frames(video_path, output_folder="dataset/tests"):
    """
    Extract frames at 1 FPS from video
    Returns: Number of saved frames
    """
    os.makedirs(output_folder, exist_ok=True)
    
    cap = cv2.VideoCapture(video_path)
    original_fps = cap.get(cv2.CAP_PROP_FPS)
    target_fps = 1
    frame_interval = int(original_fps / target_fps)
    count = 0
    saved = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if count % frame_interval == 0:
            name = f"test{saved}.jpg"
            cv2.imwrite(os.path.join(output_folder, name), frame)
            saved += 1
        count += 1
    
    cap.release()
    print(f"Extracted {saved} frames at 1 FPS")
    return saved