import os

from routes.page_routes import page_bp
from routes.api_routes import api_bp
from flask import Flask

from services.data_service import load_data


app = Flask(
    __name__,
    static_folder=None if os.environ.get("VERCEL") == "1" else "public/static",
    static_url_path="/static",
)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

app.register_blueprint(page_bp)
app.register_blueprint(api_bp)

app.config["DATA"] = load_data()

if __name__ == "__main__":
    app.run(debug=True)