import cv2
import mediapipe as mp
import numpy as np
import os
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# Initialize MediaPipe HandLandmarker ONCE globally to save resources
model_path = os.path.join(os.path.dirname(__file__), '..', 'models', 'hand_landmarker.task')
base_options = python.BaseOptions(model_asset_path=model_path)
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=2,
    min_hand_detection_confidence=0.5,
    min_tracking_confidence=0.5,
    running_mode=vision.RunningMode.IMAGE
)
hands = vision.HandLandmarker.create_from_options(options)

def extract_features(video_path, max_frames=32):
    """
    Extracts MediaPipe hand landmarks from a video file.
    Uses adaptive uniform temporal sampling across the entire video.
    Output shape: (1, 32, 126)
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError("Could not open video file.")

    frames = []
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        frames.append(frame)
            
    cap.release()
    
    total_frames = len(frames)
    if total_frames == 0:
        raise ValueError("Video is empty or could not be processed")
        
    # Adaptive uniform temporal sampling (matches Colab training exactly)
    indices = np.linspace(0, total_frames - 1, max_frames, dtype=int)
    
    features = []
    hands_detected_ever = False
    
    for idx in indices:
        frame = frames[idx]
        
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)
        
        results = hands.detect(mp_image)
        
        frame_features = np.zeros(126) # 2 hands * 21 landmarks * 3 coordinates
        
        if results.hand_landmarks:
            hands_detected_ever = True
            for i, hand_landmarks in enumerate(results.hand_landmarks):
                if i > 1: # Max 2 hands
                    break
                
                # Extract coordinates
                hand_coords = []
                for landmark in hand_landmarks:
                    hand_coords.append([landmark.x, landmark.y, landmark.z])
                
                hand_coords = np.array(hand_coords)
                
                wrist_x = hand_coords[0][0]
                wrist_y = hand_coords[0][1]
                wrist_z = hand_coords[0][2]
                
                hand_coords[:,0] -= wrist_x
                hand_coords[:,1] -= wrist_y
                hand_coords[:,2] -= wrist_z
                
                flattened_coords = hand_coords.flatten()
                
                start_idx = i * 63
                end_idx = start_idx + 63
                frame_features[start_idx:end_idx] = flattened_coords
                
        features.append(frame_features)
        
    if not hands_detected_ever:
        raise ValueError("No hands detected in video")
        
    features_array = np.array(features)
    
    # Add batch dimension
    features_array = np.expand_dims(features_array, axis=0)
    
    # Crucial assertion
    assert features_array.shape == (1, max_frames, 126), f"Expected shape (1, {max_frames}, 126) but got {features_array.shape}"
    
    return features_array
