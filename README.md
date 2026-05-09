# Continuous Learning AI System for Indian Sign Language (ISL) Translation

## Overview
This project is an end-to-end Machine Learning pipeline and web application for translating Indian Sign Language (ISL) gestures from videos into human-readable sentences. It incorporates a Human-in-the-Loop (HITL) feedback system to enable continuous learning and model improvement over time.

## Architecture

1.  **Frontend**: A simple, minimal web interface built with HTML5, CSS3, and Vanilla JavaScript.
2.  **Backend**: A Flask application that handles file uploads, validation, and REST API endpoints.
3.  **Feature Extraction**: Video frames are sampled and processed using **MediaPipe Hands** to extract 3D hand landmarks. These are normalized into a strictly constrained `(1, 150, 126)` tensor.
4.  **Inference**: A pre-trained Deep Learning model (currently a placeholder `.keras` model) predicts the gloss from the spatial-temporal features.
5.  **Mapping**: The predicted gloss is mapped to a contextual sentence using a static dictionary.
6.  **Human-in-the-Loop (HITL)**: Users can correct predictions via the UI. These corrections are stored in a **SQLite** database and can be managed via the Admin Dashboard.

## Setup Instructions

1.  **Environment Setup**:
    Ensure you have Python 3.8+ installed.
    ```bash
    pip install -r requirements.txt
    ```
    *(Note: dependencies include `Flask`, `Flask-SQLAlchemy`, `mediapipe`, `opencv-python`, `numpy`, `tensorflow`, `Werkzeug`)*

2.  **Initialize Database**:
    The SQLite database is automatically created in the `instance/` folder when the app starts.

3.  **Generate Dummy Model**:
    Before running the app, generate the placeholder Keras model:
    ```bash
    python models/generate_model.py
    ```

4.  **Run Application**:
    ```bash
    python app.py
    ```
    The app will be available at `http://127.0.0.1:5000`.

## Endpoints
*   `GET /`: Home page
*   `GET /predict_ui`: Translation UI
*   `GET /admin`: Admin Dashboard
*   `POST /predict`: Upload `.mp4` video for inference
*   `POST /feedback`: Submit HITL corrections
*   `GET /admin/feedback`: List all feedback (optionally filter by `?status=pending`)
*   `POST /admin/feedback/<id>/approve`: Approve feedback
*   `POST /admin/feedback/<id>/reject`: Reject feedback
*   `POST /admin/train`: Trigger retraining pipeline (Mock)

## Future Scope
*   **Seq2Seq Translation**: Replace the static dictionary mapping with a Sequence-to-Sequence (Seq2Seq) neural translation model to generate dynamic, natural sentences directly from glosses.
*   **Transformer Architecture**: Upgrade the core spatial-temporal feature extraction and classification backend from Bi-LSTM to a modern Vision Transformer or spatial-temporal Transformer-based architecture for better long-term dependency modeling.
