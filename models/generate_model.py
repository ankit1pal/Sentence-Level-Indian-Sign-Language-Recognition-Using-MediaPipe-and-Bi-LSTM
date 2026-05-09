import tensorflow as tf
import os
import json

def generate_dummy_model():
    base_dir = os.path.dirname(os.path.dirname(__file__))
    model_dir = os.path.join(base_dir, 'models')
    os.makedirs(model_dir, exist_ok=True)
    
    classes_path = os.path.join(base_dir, 'data', 'classes.json')
    with open(classes_path, 'r') as f:
        classes = json.load(f)
        
    num_classes = len(classes)
    
    # Input shape is (150, 126) for a single sequence, batch size is None
    inputs = tf.keras.Input(shape=(150, 126))
    
    # A simple layer to generate random outputs based on input
    x = tf.keras.layers.GlobalAveragePooling1D()(inputs)
    x = tf.keras.layers.Dense(64, activation='relu')(x)
    outputs = tf.keras.layers.Dense(num_classes, activation='softmax')(x)
    
    model = tf.keras.Model(inputs=inputs, outputs=outputs)
    
    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
    
    model_path = os.path.join(model_dir, 'model.keras')
    model.save(model_path)
    print(f"Saved dummy model with {num_classes} classes to {model_path}")

if __name__ == "__main__":
    generate_dummy_model()
