from flask import Blueprint, request, jsonify, current_app, render_template
import os
from werkzeug.utils import secure_filename
from services.ml_service import ml_service
from utils.logger import logger

bp = Blueprint('predict', __name__)

ALLOWED_EXTENSIONS = {'mp4', 'webm'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@bp.route('/', methods=['GET'])
def index():
    return render_template('index.html')

@bp.route('/predict_ui', methods=['GET'])
def predict_ui():
    return render_template('predict.html')

@bp.route('/predict', methods=['POST'])
def predict():
    try:
        # Check if the post request has the file part
        if 'file' not in request.files:
            return jsonify({"error": "No file part in the request"}), 400
            
        file = request.files['file']
        
        # If user does not select file, browser also submit an empty part without filename
        if file.filename == '':
            return jsonify({"error": "No selected file"}), 400
            
        if not allowed_file(file.filename):
            return jsonify({"error": "Invalid file type. Only .mp4 is allowed."}), 400
            
        if file:
            filename = secure_filename(file.filename)
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            logger.info(f"Received prediction request for file: {filename}")
            
            # Predict
            try:
                result = ml_service.predict(filepath)
                
                # Cleanup (optional, but good practice if not needed anymore)
                # os.remove(filepath)
                
                if "error" in result:
                    # e.g. "No hands detected" fallback
                    return jsonify(result), 400
                    
                result["video_filename"] = filename # return for feedback linking
                return jsonify(result), 200
                
            except ValueError as e:
                logger.error(f"Validation Error: {str(e)}")
                return jsonify({"error": str(e)}), 400
            except Exception as e:
                logger.error(f"Prediction Error: {str(e)}")
                return jsonify({"error": "An error occurred during prediction"}), 500
                
    except Exception as e:
        logger.error(f"Unexpected Error in /predict: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
