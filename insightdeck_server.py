import os, sys, json, logging, winsound
import orchestra.magick as magick
from orchestra.orchestra import Orchestra
from collections import deque
from flask import Flask, jsonify, request, send_file, url_for
from flask_cors import CORS
import secrets
from datetime import datetime, timedelta
#sys.path.append(os.getcwd())

logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# --------- Variables ----------------
data_store = {}
download_tokens = {}  # Store temporary download tokens
# ------------------------------------

@app.route("/initialize", methods=["POST"])
def initialize():
    """
    Use: POST request
    Input:
    data = {
        "company": "company name here",
        "num_slides": "number of slides"
    }
    
    Output:
    data = {
        "slides" = ["Slide 1", "Slide 2", ...]
    }
    """
    try:
        data = request.get_json()
        print(data)
        print("Received initialization request")
        data_store["company"] = data["company"]
        data_store["num_slides"] = data["num_slides"]
        
        orch = Orchestra(data_store["company"], "", data_store["num_slides"])
        slides = orch.ask_for_slide_titles()
        data_store["slides"] = slides
        
        return jsonify({"message": "Information received", "data": data_store, "slides": slides}), 200
    except KeyError as e:
        return jsonify({"error": "company or num_slides keys not provided in input."}), 400


@app.route("/editslides", methods=["POST"])
def edit_slides():
    """
    Use: Post request
    
    Input:
    data = {
        "op": "add" or "delete",
        "slide_num": slide number to delete of type int. 0 indexed
        "slide_name": if op == "add", then include a slide name here to be added at the index slide_num
    }
    
    Output:
    data = {
        "slides": ["Slide 1", "Slide 2", ...] where the list of slides has been edited
    }
    """
    user_input = request.get_json()
    try:
        if user_input["op"] == "delete":
            slide_number = int(user_input["slide_num"]) - 1
            data_store["slides"].pop(slide_number)
        elif user_input["op"] == "add":
            if int(user_input["slide_num"]) < 1:
                raise ValueError
            slide_number = int(user_input["slide_num"]) - 1
            data_store["slides"].insert(slide_number, user_input["slide_name"])
        else:
            print("Invalid input")
        return data_store["slides"]
    except ValueError:
        print("Invalid value for the slide number")
    except IndexError:
        print("Invalid index to delete from slide titles")

@app.route("/run", methods=["GET"])
def run():
    """
    Use: GET request
    
    No input
    
    Output:
    data = {
        "download_url": "http://localhost:5000/download/j-7pWU9CBacDTdQjKsbNMw"
    }
    """
    try:
        magick.main(data_store["company"], data_store["slides"])
        
        pptx_path = f"slide_gen/output/{data_store['company']}_output.pptx"
        
        # Generate a temporary token
        token = secrets.token_urlsafe(16)
        # Store token with expiration (1 hour from now)
        download_tokens[token] = {
            "path": pptx_path,
            "expires": datetime.now() + timedelta(hours=1)
        }
        
        # Return the download URL
        download_url = url_for("download_file", token=token, _external=True)
        return jsonify({
            "message": "File ready for download",
            "download_url": download_url
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/download/<token>", methods=["GET"])
def download_file(token):
    """
    You don't need to use this endpoint. /run uses it itself. It's like a helper function.
    """
    try:
        if token not in download_tokens:
            return jsonify({"error": "Invalid or expired download link"}), 404
            
        token_data = download_tokens[token]
        if datetime.now() > token_data["expires"]:
            del download_tokens[token]
            return jsonify({"error": "Download link has expired"}), 410
            
        # Send the file
        return send_file(
            token_data["path"],
            as_attachment=True,
            download_name=f"{data_store['company']}_output.pptx",
            mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation"
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def start():
    # Run the Flask server
    app.run(host="0.0.0.0", port=5000)
        
if __name__ == "__main__":
    start()