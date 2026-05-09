from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Feedback(db.Model):
    __tablename__ = 'feedback'
    
    id = db.Column(db.Integer, primary_key=True)
    video_filename = db.Column(db.String(255), nullable=False)
    predicted_gloss = db.Column(db.String(255), nullable=False)
    corrected_gloss = db.Column(db.String(255), nullable=True)
    confidence = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), nullable=False, default="pending")
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'video_filename': self.video_filename,
            'predicted_gloss': self.predicted_gloss,
            'corrected_gloss': self.corrected_gloss,
            'confidence': self.confidence,
            'status': self.status,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }
