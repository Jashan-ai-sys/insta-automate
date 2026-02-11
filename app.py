"""
Flask Web App for Cloud Run
Provides HTTP endpoints to trigger the Instagram automation pipeline.
Designed to run on Google Cloud Run with Cloud Scheduler.
"""
from flask import Flask, jsonify, request
import threading
import os
import sys
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import run_pipeline

app = Flask(__name__)

# Lock to prevent multiple simultaneous runs
lock = threading.Lock()

# Track last run status
last_run = {
    "status": "idle",
    "started_at": None,
    "finished_at": None,
    "topic": None,
    "error": None
}


@app.route('/')
def home():
    return jsonify({
        "service": "Instagram Automation Bot",
        "status": "running",
        "endpoints": {
            "/health": "Health check",
            "/run?topic=AI+Agents": "Trigger carousel generation + posting",
            "/status": "Check last run status"
        }
    })


@app.route('/health')
def health():
    """Health check endpoint for Cloud Run."""
    return jsonify({"status": "healthy", "timestamp": datetime.utcnow().isoformat()}), 200


@app.route('/run')
def run_bot():
    """Trigger the automation pipeline."""
    if lock.locked():
        return jsonify({
            "status": "error", 
            "message": "Bot is already running. Check /status for progress."
        }), 429
    
    # Get topic from query param, default to "AI Agents"
    topic = request.args.get("topic", "AI Agents")
    auto_post = request.args.get("post", "true").lower() == "true"
    
    def run_job():
        with lock:
            last_run["status"] = "running"
            last_run["started_at"] = datetime.utcnow().isoformat()
            last_run["topic"] = topic
            last_run["error"] = None
            
            print(f"☁️ Cloud Run: Starting automation job (topic={topic})")
            try:
                run_pipeline(topic=topic, auto_post=auto_post)
                last_run["status"] = "completed"
                print("☁️ Cloud Run: Job completed successfully.")
            except Exception as e:
                last_run["status"] = "failed"
                last_run["error"] = str(e)
                print(f"☁️ Cloud Run: Job failed: {e}")
            finally:
                last_run["finished_at"] = datetime.utcnow().isoformat()

    # Run in background thread so Cloud Run gets immediate response
    thread = threading.Thread(target=run_job)
    thread.start()
    
    return jsonify({
        "status": "started",
        "topic": topic,
        "auto_post": auto_post,
        "message": "Automation job started. Check /status for progress."
    })


@app.route('/status')
def status():
    """Check the status of the last/current run."""
    return jsonify(last_run)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=True)
