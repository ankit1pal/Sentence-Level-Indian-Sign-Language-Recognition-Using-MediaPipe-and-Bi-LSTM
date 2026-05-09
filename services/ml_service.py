import os
import json
import numpy as np
import tensorflow as tf
from services.feature_extraction import extract_features
from utils.logger import logger

class MLService:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MLService, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance
        
    def _initialize(self):
        base_dir = os.path.dirname(os.path.dirname(__file__))
        model_path = os.path.join(base_dir, 'models', 'model.keras')
        classes_path = os.path.join(base_dir, 'data', 'classes.json')
        gloss_path = os.path.join(base_dir, 'data', 'gloss_to_sentence.json')
        
        logger.info("Initializing MLService and loading Keras model ONCE...")
        
        try:
            self.model = tf.keras.models.load_model(model_path)
            logger.info("Model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            self.model = None
            
        with open(classes_path, 'r') as f:
            full_classes = json.load(f)
            
        if self.model is not None:
            # Dynamically determine how many classes the model supports
            model_output_size = self.model.output_shape[-1]
            if len(full_classes) != model_output_size:
                logger.warning(f"Model output shape ({model_output_size}) differs from classes.json ({len(full_classes)}). Slicing classes.")
            self.classes = full_classes[:model_output_size]
        else:
            self.classes = full_classes
            
        with open(gloss_path, 'r') as f:
            self.gloss_to_sentence = json.load(f)
            
    def reload_state(self):
        """
        Hot-reloads the Keras model and classes.json from disk.
        To be called after the active learning pipeline mutates the architecture.
        """
        logger.info("Hot-reloading MLService state...")
        self._initialize()
            
    def predict(self, video_path):
        if self.model is None:
            raise RuntimeError("Model is not loaded.")
            
        try:
            # 1. Extract features
            features = extract_features(video_path)
            
            # 2. Validate shape
            if features.shape != (1, 150, 126):
                raise ValueError(f"Invalid feature shape. Expected (1, 150, 126), got {features.shape}")
                
            # 3. Run inference
            predictions = self.model.predict(features, verbose=0)
            
            # 4. Get probabilities for the first (and only) item in batch
            probs = predictions[0]
            
            # 5. Extract top 3
            top_3_indices = np.argsort(probs)[-3:][::-1]
            
            top_3 = []
            for idx in top_3_indices:
                gloss = self.classes[idx]
                top_3.append({
                    "gloss": gloss,
                    "confidence": float(probs[idx])
                })
                
            # Primary prediction
            primary_idx = top_3_indices[0]
            primary_gloss = self.classes[primary_idx]
            primary_sentence = self.gloss_to_sentence.get(primary_gloss, primary_gloss)
            primary_confidence = float(probs[primary_idx])
            
            return {
                "gloss": primary_gloss,
                "sentence": primary_sentence,
                "confidence": primary_confidence,
                "top_3": top_3
            }
            
        except ValueError as ve:
            if "No hands detected" in str(ve):
                # Specific fallback for no hands
                return {
                    "error": "No hands detected in video",
                    "confidence": 0.0
                }
            raise ve
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            raise e

# Create the singleton instance eagerly if needed, or lazily on first import
ml_service = MLService()
