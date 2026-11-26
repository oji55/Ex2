"""Simple Finance Tracker REST API."""

from flask import Flask, jsonify, request

app = Flask(__name__)

expenses = []
next_id = 1


@app.route("/")
def home():
    return jsonify({"message": "Finance Tracker API", "status": "running"})


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


@app.route("/expenses", methods=["GET"])
def get_expenses():
    return jsonify({"expenses": expenses, "count": len(expenses)})


@app.route("/expenses", methods=["POST"])
def add_expense():
    global next_id
    data = request.get_json(silent=True) or {}
    description = data.get("description")
    amount = data.get("amount")

    if not description or amount is None:
        return jsonify({"error": "description and amount are required"}), 400
    if not isinstance(amount, (int, float)) or amount <= 0:
        return jsonify({"error": "amount must be a positive number"}), 400

    expense = {"id": next_id, "description": description, "amount": amount}
    expenses.append(expense)
    next_id += 1
    return jsonify(expense), 201


@app.route("/expenses/<int:expense_id>", methods=["GET"])
def get_expense(expense_id):
    expense = next((e for e in expenses if e["id"] == expense_id), None)
    if expense is None:
        return jsonify({"error": "expense not found"}), 404
    return jsonify(expense)


@app.route("/expenses/<int:expense_id>", methods=["DELETE"])
def delete_expense(expense_id):
    global expenses
    expense = next((e for e in expenses if e["id"] == expense_id), None)
    if expense is None:
        return jsonify({"error": "expense not found"}), 404
    expenses = [e for e in expenses if e["id"] != expense_id]
    return jsonify({"message": "expense deleted", "expense": expense})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
