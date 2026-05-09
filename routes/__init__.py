from flask import Blueprint

bp = Blueprint('predict', __name__)

from routes import predict_routes
