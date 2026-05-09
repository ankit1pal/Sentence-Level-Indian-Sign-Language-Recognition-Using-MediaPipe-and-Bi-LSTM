from flask import Blueprint, request, jsonify, render_template
from database import db, Feedback
from utils.logger import logger

bp = Blueprint('admin', __name__)

@bp.route('/admin', methods=['GET'])
def admin_dashboard():
    return render_template('admin.html')

@bp.route('/admin/feedback', methods=['GET'])
def list_feedback():
    try:
        status_filter = request.args.get('status')
        if status_filter:
            feedbacks = Feedback.query.filter_by(status=status_filter).order_by(Feedback.timestamp.desc()).all()
        else:
            feedbacks = Feedback.query.order_by(Feedback.timestamp.desc()).all()
            
        return jsonify([f.to_dict() for f in feedbacks]), 200
        
    except Exception as e:
        logger.error(f"Error listing feedback: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@bp.route('/admin/feedback/<int:id>/approve', methods=['POST'])
def approve_feedback(id):
    try:
        feedback = db.session.get(Feedback, id)
        if not feedback:
            return jsonify({"error": "Feedback not found"}), 404
            
        feedback.status = "approved"
        db.session.commit()
        
        logger.info(f"Feedback {id} approved.")
        return jsonify({"message": "Feedback approved"}), 200
        
    except Exception as e:
        logger.error(f"Error approving feedback: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
        
@bp.route('/admin/feedback/<int:id>/reject', methods=['POST'])
def reject_feedback(id):
    try:
        feedback = db.session.get(Feedback, id)
        if not feedback:
            return jsonify({"error": "Feedback not found"}), 404
            
        feedback.status = "rejected"
        db.session.commit()
        
        logger.info(f"Feedback {id} rejected.")
        return jsonify({"message": "Feedback rejected"}), 200
        
    except Exception as e:
        logger.error(f"Error rejecting feedback: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

from services.training_service import check_and_promote_classes

@bp.route('/admin/train', methods=['POST'])
def trigger_retraining():
    try:
        logger.info("Triggered active learning evaluation pipeline.")
        result = check_and_promote_classes()
        
        if result['status'] == 'success':
            return jsonify({
                "success": True, 
                "message": result['message'],
                "new_vocab_size": result.get('vocab_size')
            }), 200
        else:
            return jsonify({
                "success": True, 
                "message": result['message']
            }), 200
            
    except Exception as e:
        logger.error(f"Error triggering retraining: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
