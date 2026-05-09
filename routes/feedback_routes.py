from flask import Blueprint, request, jsonify
from database import db, Feedback
from utils.logger import logger

bp = Blueprint('feedback', __name__)

@bp.route('/feedback', methods=['POST'])
def submit_feedback():
    try:
        data = request.get_json()
        
        # Validation
        if not data:
            return jsonify({"error": "Invalid JSON payload"}), 400
            
        required_fields = ['video_filename', 'predicted_gloss', 'confidence']
        for field in required_fields:
            if field not in data:
                return jsonify({"error": f"Missing required field: {field}"}), 400
                
        # Optional field
        corrected_gloss = data.get('corrected_gloss', None)
        
        feedback = Feedback(
            video_filename=data['video_filename'],
            predicted_gloss=data['predicted_gloss'],
            corrected_gloss=corrected_gloss,
            confidence=float(data['confidence']),
            status="pending"
        )
        
        db.session.add(feedback)
        db.session.commit()
        
        logger.info(f"Feedback saved for video {data['video_filename']}. Corrected: {corrected_gloss}")
        
        return jsonify({"message": "Feedback submitted successfully"}), 201
        
    except Exception as e:
        logger.error(f"Error submitting feedback: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
