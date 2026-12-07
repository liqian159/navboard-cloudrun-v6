from flask import Flask, jsonify, render_template

from .showdata.data import RISK_FREE_RATE, build_products

app = Flask(__name__)


@app.route("/health")
def health():
    return jsonify({"success": True, "message": "ok"})


@app.route("/")
def index():
    products = build_products()

    return render_template(
        "index.html",
        products=products,
        rf_pct=f"{RISK_FREE_RATE * 100:g}",
        update_date=products[0]["navData"][-1]["date"] if products and products[0]["navData"] else "-",
    )


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/cooperate")
def cooperate():
    return render_template("cooperate.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5006, debug=True)
