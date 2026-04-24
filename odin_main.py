from flask import Flask
from flask_cors import CORS
from rest.alarm_resolve3 import alarm_resolution_api

app = Flask(__name__)
CORS(app, resources={
    r"/*": {
        "origins": [
            "https://20.235.70.173:4300",
            "http://172.191.128.215:4444",
            "http://172.191.213.152:6000"
        ]
    }
}, supports_credentials=True)

app.register_blueprint(alarm_resolution_api)

if __name__ == "__main__":

    app.run(host="0.0.0.0", port=6000, debug=True)
