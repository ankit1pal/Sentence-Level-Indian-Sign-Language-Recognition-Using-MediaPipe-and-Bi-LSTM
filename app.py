from flask import Flask
import os
from config import Config
from database import db
from utils.logger import logger

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)

    # Ensure instance folder exists
    os.makedirs(app.instance_path, exist_ok=True)
    
    # Ensure uploads folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Register blueprints
    from routes.predict_routes import bp as predict_bp
    from routes.feedback_routes import bp as feedback_bp
    from routes.admin_routes import bp as admin_bp
    
    app.register_blueprint(predict_bp)
    app.register_blueprint(feedback_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        db.create_all()

    return app

if __name__ == '__main__':
    app = create_app()
    logger.info("Starting ISL Translation Application")
    app.run(debug=True, port=5000)
