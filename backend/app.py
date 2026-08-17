"""
Flask REST API for Fake News Detection using BERT.

Endpoints:
    GET  /                  - Health check
    GET  /api/health        - API health status
    POST /api/predict       - Predict if news is fake or real
    POST /api/predict/batch - Batch prediction for multiple articles

Usage:
    python -m backend.app
"""

import os
import sys
import time
from datetime import datetime

from flask import Flask, request, jsonify
from flask_cors import CORS

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.config import Config
from backend.model.predict import predictor

# Initialize Flask app
app = Flask(__name__)
app.config["SECRET_KEY"] = Config.SECRET_KEY

# Enable CORS for frontend communication
CORS(app, resources={
    r"/api/*": {
        "origins": ["*"],  # In production, restrict to your frontend domain
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})


@app.before_request
def log_request():
    """Log incoming requests for monitoring."""
    if request.endpoint and request.endpoint != "static":
        print(f"[{datetime.now().strftime('%H:%M:%S')}] "
              f"{request.method} {request.path}")


# ========================
# API ENDPOINTS
# ========================

@app.route("/", methods=["GET"])
def home():
    """Root endpoint - returns API information."""
    return jsonify({
        "name": "Fake News Detection API",
        "version": "1.0.0",
        "model": "BERT (bert-base-uncased)",
        "description": "Detect fake news using BERT Transformer deep learning model",
        "endpoints": {
            "GET /": "API information",
            "GET /api/health": "Health check",
            "POST /api/predict": "Predict single article",
            "POST /api/predict/batch": "Predict multiple articles"
        },
        "status": "running"
    })


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint to verify API and model status."""
    return jsonify({
        "status": "healthy",
        "model_loaded": predictor.is_loaded,
        "model_type": "BERT Transformer",
        "model_name": Config.MODEL_NAME,
        "max_token_length": Config.MAX_LEN,
        "timestamp": datetime.now().isoformat()
    })


@app.route("/api/predict", methods=["POST"])
def predict():
    """
    Predict whether a news article is fake or real.

    Request Body (JSON):
        {
            "text": "Your news article text here..."
        }

    Response (JSON):
        {
            "prediction": "FAKE" or "REAL",
            "confidence": 95.5,
            "probabilities": {"FAKE": 95.5, "REAL": 4.5},
            "processing_time_ms": 150,
            "status": "success"
        }
    """
    try:
        # Validate request
        if not request.is_json:
            return jsonify({
                "error": "Request must be JSON. Set Content-Type: application/json",
                "status": "error"
            }), 400

        data = request.get_json()

        if "text" not in data:
            return jsonify({
                "error": "Missing 'text' field in request body",
                "status": "error",
                "example": {"text": "Your news article text here..."}
            }), 400

        text = data["text"].strip()

        if len(text) < 10:
            return jsonify({
                "error": "Text is too short. Please provide at least 10 characters.",
                "status": "error"
            }), 400

        if len(text) > 10000:
            return jsonify({
                "error": "Text is too long. Maximum 10,000 characters allowed.",
                "status": "error"
            }), 400

        # Make prediction
        start_time = time.time()
        result = predictor.predict(text)
        processing_time = round((time.time() - start_time) * 1000, 2)  # ms

        # Add processing time
        result["processing_time_ms"] = processing_time
        result["timestamp"] = datetime.now().isoformat()

        return jsonify(result), 200

    except Exception as e:
        print(f"[ERROR] Prediction failed: {str(e)}")
        return jsonify({
            "error": f"Internal server error: {str(e)}",
            "status": "error"
        }), 500


@app.route("/api/predict/batch", methods=["POST"])
def predict_batch():
    """
    Batch prediction for multiple news articles.

    Request Body (JSON):
        {
            "articles": [
                "First article text...",
                "Second article text...",
                "Third article text..."
            ]
        }

    Response (JSON):
        {
            "results": [...],
            "total_articles": 3,
            "summary": {"FAKE": 2, "REAL": 1},
            "total_processing_time_ms": 450,
            "status": "success"
        }
    """
    try:
        if not request.is_json:
            return jsonify({
                "error": "Request must be JSON",
                "status": "error"
            }), 400

        data = request.get_json()

        if "articles" not in data:
            return jsonify({
                "error": "Missing 'articles' field. Provide a list of article texts.",
                "status": "error"
            }), 400

        articles = data["articles"]

        if not isinstance(articles, list) or len(articles) == 0:
            return jsonify({
                "error": "'articles' must be a non-empty list of strings",
                "status": "error"
            }), 400

        if len(articles) > 50:
            return jsonify({
                "error": "Maximum 50 articles per batch request",
                "status": "error"
            }), 400

        # Process all articles
        start_time = time.time()
        results = []
        summary = {"FAKE": 0, "REAL": 0}

        for idx, article_text in enumerate(articles):
            if not isinstance(article_text, str) or len(article_text.strip()) < 10:
                results.append({
                    "index": idx,
                    "error": "Text too short or invalid",
                    "status": "error"
                })
                continue

            result = predictor.predict(article_text.strip())
            result["index"] = idx
            result["text_preview"] = article_text[:100] + "..." if len(article_text) > 100 else article_text
            results.append(result)

            if result["status"] == "success":
                summary[result["prediction"]] += 1

        total_time = round((time.time() - start_time) * 1000, 2)

        return jsonify({
            "results": results,
            "total_articles": len(articles),
            "summary": summary,
            "total_processing_time_ms": total_time,
            "timestamp": datetime.now().isoformat(),
            "status": "success"
        }), 200

    except Exception as e:
        print(f"[ERROR] Batch prediction failed: {str(e)}")
        return jsonify({
            "error": f"Internal server error: {str(e)}",
            "status": "error"
        }), 500


# ========================
# ERROR HANDLERS
# ========================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "error": "Endpoint not found",
        "status": "error",
        "available_endpoints": {
            "GET /": "API information",
            "GET /api/health": "Health check",
            "POST /api/predict": "Single prediction",
            "POST /api/predict/batch": "Batch prediction"
        }
    }), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({
        "error": "Method not allowed",
        "status": "error"
    }), 405


@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        "error": "Internal server error",
        "status": "error"
    }), 500


# ========================
# APP STARTUP
# ========================

def create_app():
    """Application factory function."""
    # Load model on startup
    print("\n" + "=" * 50)
    print("Starting Fake News Detection API Server")
    print("=" * 50)
    predictor.load_model()
    print("=" * 50 + "\n")
    return app


if __name__ == "__main__":
    app = create_app()
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )