# ============================================================
#  app.py  —  Wallets & Weaknesses  |  Main Flask Application
#  Run:  python app.py
#  Then open:  http://127.0.0.1:5000
# ============================================================

from flask import Flask, render_template, request, jsonify, session

app = Flask(__name__)
app.secret_key = "wallets_weaknesses_sciencefair_2025"

# ─────────────────────────────────────────────
#  PURCHASE ANALYSIS LOGIC  (from Colab demo)
# ─────────────────────────────────────────────

CATEGORY_MAP = {
    "meal": 8, "beverage": 9, "transportation": 6,
    "school": 7, "clothes": 6, "combination": 7,
    "snack": 9, "other": 7, "charity": 10
}

def evaluate_purchase(price, emotion, surroundings, budget, category):
    category = category.lower().strip()
    category_value = CATEGORY_MAP.get(category, 7)

    if category == "charity":
        return "Yes, as long as you have the funds for it", "approve"
    if price > budget:
        return "You sure about that...", "deny"
    if emotion >= 2 and price > 40:
        return "Emotional spending detected — consider it thoroughly", "caution"
    if surroundings >= 9 and price > 50:
        return "Impulsive environment — think it through before continuing", "caution"
    if category == "transportation" and price > 18:
        return "Inflation is crazy nowadays, are there alternatives?", "caution"
    if category == "combination" and price < 40:
        return "Emotionally beneficial purchase, could lead to emotional spending habits", "caution"
    if category == "snack" and price > 8 and price < 0.10 * budget:
        return "Everyone needs a pick me up snack sometimes, worth it", "approve"
    if category == "meal" and 10 < price < 20 and price < 0.20 * budget:
        return "Reasonable meal, I would say its worth it", "approve"
    if category == "clothes" and emotion >= 2:
        return "Retail therapy approved, but it's emotional spending so beware", "caution"
    if budget <= 10:
        if category in ["meal", "snack"] and price < 0.70 * budget:
            return "Budget low — but I'll make an exception", "caution"
        return "Budget extremely low — proceed with caution", "deny"
    if category == "school" and surroundings < 8.5:
        return "School memorabilia is important, but beware", "caution"
    if category == "snack" and surroundings < 8.5:
        return "Maybe think it through before you purchase", "caution"
    if category == "beverage" and price > 0.15 * budget:
        return "Ooo Pricey, not worth it", "deny"
    if category == "meal" and surroundings < 7:
        return "Not ideal, but approved if there is nowhere else", "caution"
    if emotion == 1 and price < 0.30 * budget:
        return "You deserve to treat yourself for being financially responsible", "approve"
    if price > 100:
        return "Historically people often regret these purchases", "deny"
    if price < budget * 0.15:
        return "Low-risk purchase — records show it being worth it", "approve"

    BP = (price / budget) * 100
    P  = min(price, 100)
    E  = emotion * 10
    S  = surroundings * 10
    C  = category_value * 10
    score = (BP * 0.25) + (P * 0.20) + (E * 0.20) + (S * 0.20) + (C * 0.15)

    if score <= 50:
        return "This seems pretty worth it", "approve"
    if score <= 75:
        return "Hmmm, think this through a little.", "caution"
    return "Uhhh, sorry but it's a bad decision unless required", "deny"


# ─────────────────────────────────────────────
#  BUDGET PLANNER LOGIC
# ─────────────────────────────────────────────

def budget_advice(income, fixed_expenses, savings_goal_pct, primary_category):
    remaining  = income - fixed_expenses
    savings_amt = income * (savings_goal_pct / 100)
    spendable   = remaining - savings_amt

    if remaining <= 0:
        return {
            "status": "deny",
            "verdict": "Your fixed expenses exceed your income — you need to cut costs immediately.",
            "breakdown": {},
            "tips": [
                "Look for cheaper housing, transport, or cancel unused subscriptions.",
                "Consider ways to increase your income (part-time work, gig jobs).",
                "Talk to a trusted adult about restructuring your expenses."
            ]
        }

    if spendable < 0:
        return {
            "status": "caution",
            "verdict": f"Your savings goal is too high given your fixed costs. Lower it or increase income.",
            "breakdown": {"fixed": fixed_expenses, "savings": savings_amt, "spendable": 0},
            "tips": [
                "Reduce savings goal percentage temporarily.",
                "Cut one or two fixed expenses.",
                "Add a side income stream."
            ]
        }

    alloc = {
        "Food":          round(spendable * 0.35, 2),
        "Entertainment": round(spendable * 0.20, 2),
        "Clothing":      round(spendable * 0.15, 2),
        "Transport":     round(spendable * 0.10, 2),
        "Misc":          round(spendable * 0.20, 2),
    }

    status = "approve" if spendable > income * 0.20 else "caution"

    tips = []
    if savings_goal_pct < 10:
        tips.append("Try to save at least 10% of your income — even small amounts compound fast.")
    if fixed_expenses > income * 0.60:
        tips.append("Fixed expenses are over 60% of income. Look for one thing to reduce.")
    if spendable > income * 0.40:
        tips.append("You have great flexibility! Consider investing some of the extra.")
    if primary_category == "Entertainment" and alloc["Entertainment"] < 20:
        tips.append("Entertainment budget is tight — look for free local events.")
    if not tips:
        tips.append("Solid plan! Review it monthly and adjust as your income changes.")

    return {
        "status": status,
        "verdict": f"You have ${spendable:.2f} to spend freely after fixed costs and savings.",
        "breakdown": {
            "income":    income,
            "fixed":     fixed_expenses,
            "savings":   round(savings_amt, 2),
            "spendable": round(spendable, 2),
            "allocation": alloc
        },
        "tips": tips
    }


# ─────────────────────────────────────────────
#  ROUTES  (Pages)
# ─────────────────────────────────────────────

@app.route("/")
def dashboard():
    return render_template("dashboard.html")

@app.route("/purchase")
def purchase():
    return render_template("purchase.html")

@app.route("/budgeting")
def budgeting():
    return render_template("budgeting.html")

@app.route("/tips")
def tips():
    return render_template("tips.html")


# ─────────────────────────────────────────────
#  API ENDPOINTS  (called by JavaScript)
# ─────────────────────────────────────────────

@app.route("/api/evaluate", methods=["POST"])
def api_evaluate():
    """Evaluate a single purchase and deduct from session budget."""
    data       = request.json
    price      = float(data["price"])
    emotion    = float(data["emotion"])
    surroundings = float(data["surroundings"])
    category   = data["category"]

    # Initialise budget from request if not yet in session
    budget = session.get("budget")
    if budget is None:
        budget = float(data.get("budget_init", 100))
        session["budget"] = budget

    result, status = evaluate_purchase(price, emotion, surroundings, budget, category)
    session["budget"] = round(float(session["budget"]) - price, 2)

    history = session.get("history", [])
    history.append({
        "type": "purchase", "price": price, "category": category,
        "result": result, "status": status, "remaining": session["budget"]
    })
    session["history"] = history[-30:]

    return jsonify({"result": result, "status": status, "remaining_budget": session["budget"]})


@app.route("/api/reset_budget", methods=["POST"])
def api_reset_budget():
    """Set or reset the active session budget."""
    new_budget = float(request.json.get("budget", 100))
    session["budget"]  = new_budget
    session["history"] = []
    return jsonify({"budget": new_budget})


@app.route("/api/budget_advice", methods=["POST"])
def api_budget_advice():
    """Return budget breakdown and tips."""
    data = request.json
    result = budget_advice(
        float(data["income"]),
        float(data.get("fixed_expenses", 0)),
        float(data["savings_goal"]),
        data.get("primary_category", "Misc")
    )
    return jsonify(result)


@app.route("/api/session_info")
def api_session_info():
    """Return current session budget and history (used by nav pill)."""
    return jsonify({
        "budget":  session.get("budget"),
        "history": session.get("history", [])
    })


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True)
