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

def extract_features(video_path, max_frames=150, sample_rate=3):
    """
    Extracts MediaPipe hand landmarks from a video file.
    Samples every `sample_rate` frames.
    Pads or truncates to `max_frames`.
    Output shape: (1, 150, 126)
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError("Could not open video file.")

    features = []
    frame_count = 0
    hands_detected_ever = False

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
            
        frame_count += 1
        
        # Sample frames
        if frame_count % sample_rate != 0:
            continue
            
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
                    hand_coords.extend([landmark.x, landmark.y, landmark.z])
                
                start_idx = i * 63
                end_idx = start_idx + 63
                frame_features[start_idx:end_idx] = hand_coords
                
        features.append(frame_features)
        
        # Early stopping if we have enough frames
        if len(features) >= max_frames:
            break
            
    cap.release()
    
    if not hands_detected_ever:
        raise ValueError("No hands detected in video")
        
    # Pad or truncate to max_frames
    features_array = np.array(features)
    num_frames = features_array.shape[0]
    
    if num_frames == 0:
        raise ValueError("Video is empty or could not be processed")
        
    if num_frames < max_frames:
        padding = np.zeros((max_frames - num_frames, 126))
        features_array = np.vstack((features_array, padding))
    elif num_frames > max_frames:
        features_array = features_array[:max_frames, :]
        
    # Add batch dimension
    features_array = np.expand_dims(features_array, axis=0)
    
    # Crucial assertion
    assert features_array.shape == (1, 150, 126), f"Expected shape (1, 150, 126) but got {features_array.shape}"
    
    return features_array
