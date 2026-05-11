import cv2
import mediapipe as mp
import numpy as np
import tensorflow as tf
import json
import os
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import time

def run_live_inference():
    print("Initializing Live Webcam Inference...")
    
    base_dir = os.path.dirname(__file__)
    model_path = os.path.join(base_dir, 'models', 'model.keras')
    classes_path = os.path.join(base_dir, 'data', 'classes.json')
    gloss_path = os.path.join(base_dir, 'data', 'gloss_to_sentence.json')

    print("Loading model...")
    model = tf.keras.models.load_model(model_path)
    
    with open(classes_path, 'r') as f:
        classes = json.load(f)
        
    with open(gloss_path, 'r') as f:
        gloss_to_sentence = json.load(f)

    # Initialize MediaPipe HandLandmarker
    mp_model_path = os.path.join(base_dir, 'models', 'hand_landmarker.task')
    base_options = python.BaseOptions(model_asset_path=mp_model_path)
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_tracking_confidence=0.5,
        running_mode=vision.RunningMode.IMAGE
    )
    hands = vision.HandLandmarker.create_from_options(options)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    sequence = []
    current_sentence = "Waiting for gesture..."

    print("Webcam successfully opened. Press 'q' to quit.")

    # We only predict every few frames to reduce lag, or we predict on every frame.
    # Since the model expects 32 frames, we maintain a rolling buffer.
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # Mirror frame for natural interaction
        frame = cv2.flip(frame, 1)

        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)
        
        results = hands.detect(mp_image)
        
        frame_features = np.zeros(126)
        
        if results.hand_landmarks:
            for i, hand_landmarks in enumerate(results.hand_landmarks):
                if i > 1: # Max 2 hands
                    break
                
                hand_coords = []
                for landmark in hand_landmarks:
                    hand_coords.append([landmark.x, landmark.y, landmark.z])
                
                hand_coords = np.array(hand_coords)
                
                # Wrist Normalization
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
                
        sequence.append(frame_features)
        
        if len(sequence) > 32:
            sequence.pop(0)
            
        if len(sequence) == 32:
            input_data = np.expand_dims(np.array(sequence), axis=0)
            predictions = model.predict(input_data, verbose=0)[0]
            
            primary_idx = np.argmax(predictions)
            primary_gloss = classes[primary_idx]
            
            # Get exactly the sentence output as requested
            current_sentence = gloss_to_sentence.get(primary_gloss, primary_gloss)
            
        # Draw the sentence cleanly on the frame without confidence percentages
        # Add a dark background rectangle for text readability
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (640, 80), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        cv2.putText(frame, current_sentence, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2, cv2.LINE_AA)
        
        cv2.imshow('Live ISL Translation', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    run_live_inference()
