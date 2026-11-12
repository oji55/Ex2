from flask import Flask, render_template

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


if __name__ == "__main__":
    # host="0.0.0.0" makes the app accessible to other devices on your network
    app.run(host="0.0.0.0", port=8000, debug=True)
