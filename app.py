from flask import Flask, jsonify
import threading
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import run_pipeline

app = Flask(__name__)

# Lock to prevent multiple simultaneous runs
lock = threading.Lock()

@app.route('/')
def home():
    return "Instagram Automation Bot is Running! Call /run to trigger."

@app.route('/run')
def run_bot():
    if lock.locked():
        return jsonify({"status": "error", "message": "Bot is already running"}), 429
    
    def run_job():
        with lock:
            print("Starting automation job...")
            try:
                # Run the pipeline
                run_pipeline(topic="AI Agents", auto_post=True)
                print("Job completed successfully.")
            except Exception as e:
                print(f"Job failed: {e}")

    # Run in background thread
    thread = threading.Thread(target=run_job)
    thread.start()
    
    return jsonify({"status": "success", "message": "Automation job started in background"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
