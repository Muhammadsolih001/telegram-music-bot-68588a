import os
import logging
from flask import Flask, jsonify

logger = logging.getLogger(__name__)

app = Flask(__name__)

@app.route('/')
def index():
    try:
        return "Telegram Music Bot is running successfully 24/7!", 200
    except Exception as e:
        logger.error(f"Error in index route: {e}")
        return "Internal Server Error", 500

@app.route('/health')
def health_check():
    try:
        return jsonify({
            "status": "healthy",
            "service": "telegram-music-bot",
            "uptime": "active"
        }), 200
    except Exception as e:
        logger.error(f"Error in health check: {e}")
        return jsonify({"status": "unhealthy", "error": str(e)}), 500

def run_http_server():
    try:
        port = int(os.getenv('PORT', 8080))
        logger.info(f"Starting keep-alive HTTP server on port {port}...")
        app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)
    except Exception as e:
        logger.critical(f"Failed to start keep-alive server: {e}", exc_info=True)

if __name__ == '__main__':
    run_http_server()