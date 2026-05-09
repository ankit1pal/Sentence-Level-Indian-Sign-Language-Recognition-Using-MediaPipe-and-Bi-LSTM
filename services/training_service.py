import os
import json
from sqlalchemy import func
from database import db, Feedback
import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras.layers import Dense
from tensorflow.keras.models import Model
from services.ml_service import ml_service

# Constants
THRESHOLD = 2
CLASSES_FILE = 'data/classes.json'
MODEL_PATH = 'models/model.keras'

def check_and_promote_classes():
    """
    Scans the database for approved feedback. If a dormant class hits the threshold,
    it is promoted to active, and the model architecture is updated.
    """
    # 1. Group by corrected_gloss and count approved entries
    class_counts = db.session.query(
        Feedback.corrected_gloss, 
        func.count(Feedback.id).label('total')
    ).filter_by(status='approved').group_by(Feedback.corrected_gloss).all()

    # Load active classes
    with open(CLASSES_FILE, 'r') as f:
        active_classes = json.load(f)
    
    new_classes_added = False

    # 2. Check for promotions
    for gloss, count in class_counts:
        if count >= THRESHOLD and gloss not in active_classes:
            print(f"🚀 PROMOTION TRIGGERED: '{gloss}' reached {count} samples!")
            active_classes.append(gloss)
            new_classes_added = True
            
            # Optional: Mark these DB records as "trained" so they aren't double-counted later
            # db.session.query(Feedback).filter_by(corrected_gloss=gloss, status='approved').update({"status": "trained"})

    # 3. If a new class was added, update JSON and mutate the model
    if new_classes_added:
        # Save new vocabulary
        with open(CLASSES_FILE, 'w') as f:
            json.dump(active_classes, f, indent=4)
        
        db.session.commit()
        
        # Trigger Model Surgery
        mutate_model_architecture(len(active_classes))
        
        # Reload live model in MLService to avoid memory state desync
        ml_service.reload_state()
        
        return {"status": "success", "message": "New classes promoted and model architecture updated ready for retraining.", "vocab_size": len(active_classes)}
    
    return {"status": "idle", "message": "No dormant classes reached the threshold.", "vocab_size": len(active_classes)}


def mutate_model_architecture(new_vocab_size):
    """
    Loads the existing Keras model, removes the old output layer, 
    and attaches a new one with the expanded vocabulary size.
    """
    print(f"🔧 Initiating Model Surgery. Expanding output layer to {new_vocab_size} neurons...")
    
    # Load your base Bi-LSTM / CNN-LSTM model
    base_model = load_model(MODEL_PATH)
    
    # Freeze all existing layers so we don't destroy the feature extraction learning
    for layer in base_model.layers[:-1]:
        layer.trainable = False

    # Extract the output of the second-to-last layer (dropping the old Softmax)
    penultimate_layer_output = base_model.layers[-2].output
    
    # Add a brand new Dense layer with the NEW vocabulary size
    new_output = Dense(new_vocab_size, activation='softmax', name=f'new_dense_out_{new_vocab_size}')(penultimate_layer_output)
    
    # Recompile the new model
    new_model = Model(inputs=base_model.input, outputs=new_output)
    new_model.compile(optimizer='adam', loss='sparse_categorical_crossentropy', metrics=['accuracy'])
    
    # Overwrite the old model
    new_model.save(MODEL_PATH)
    print("✅ Model architecture successfully expanded. Ready for transfer learning pipeline.")
