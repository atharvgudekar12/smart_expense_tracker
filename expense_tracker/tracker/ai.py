"""
Simple 'AI' for the expense tracker. No heavy libraries needed.

1. predict_category : guesses the category from the title.
   - First it learns from YOUR old expenses (matching words).
   - If nothing matches, it uses a built-in keyword list.
2. get_insights     : calculates totals, forecast, budget alert and tips.
"""
import calendar
from datetime import date
from decimal import Decimal
from django.db.models import Sum
from .models import Category, Expense

KEYWORDS = {
    "Food": ["pizza", "burger", "lunch", "dinner", "breakfast", "swiggy", "zomato",
             "restaurant", "cafe", "coffee", "tea", "snack", "biryani", "food"],
    "Groceries": ["grocery", "vegetable", "fruits", "milk", "bigbasket", "dmart", "rice", "kirana"],
    "Travel": ["uber", "ola", "bus", "train", "metro", "taxi", "petrol", "fuel", "flight", "auto", "ticket"],
    "Shopping": ["amazon", "flipkart", "shirt", "shoes", "myntra", "clothes", "mall", "jeans"],
    "Bills": ["electricity", "wifi", "internet", "recharge", "rent", "bill", "gas", "water", "jio", "airtel"],
    "Entertainment": ["movie", "netflix", "spotify", "game", "concert", "party", "prime"],
    "Health": ["doctor", "medicine", "pharmacy", "hospital", "gym", "medical"],
    "Education": ["book", "course", "udemy", "fees", "exam", "college", "tuition"],
}


def ensure_categories():
    """Make sure all default categories exist in the database."""
    for name in list(KEYWORDS.keys()) + ["Other"]:
        Category.objects.get_or_create(name=name)


def predict_category(user, title):
    ensure_categories()
    words = set(title.lower().split())

    # Step 1: learn from the user's own past expenses
    scores = {}
    for old in Expense.objects.filter(user=user).exclude(category=None):
        common = len(words & set(old.title.lower().split()))
        if common:
            scores[old.category.name] = scores.get(old.category.name, 0) + common
    if scores:
        return Category.objects.get(name=max(scores, key=scores.get))

    # Step 2: use the built-in keyword list
    text = title.lower()
    for name, keys in KEYWORDS.items():
        for k in keys:
            if k in text:
                return Category.objects.get(name=name)

    return Category.objects.get(name="Other")


def get_insights(user):
    today = date.today()
    days_in_month = calendar.monthrange(today.year, today.month)[1]
    expenses = Expense.objects.filter(user=user)

    this_month = expenses.filter(date__year=today.year, date__month=today.month)
    total = this_month.aggregate(t=Sum("amount"))["t"] or Decimal("0")

    # previous month
    py, pm = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    last_total = expenses.filter(date__year=py, date__month=pm).aggregate(t=Sum("amount"))["t"] or Decimal("0")

    # forecast = (spent so far / days passed) * days in month
    forecast = (total / today.day) * days_in_month

    # category-wise totals
    by_cat = (this_month.values("category__name").annotate(t=Sum("amount")).order_by("-t"))
    cat_data = [{"name": c["category__name"] or "Other", "total": float(c["t"])} for c in by_cat]

    tips = []
    if cat_data:
        top = cat_data[0]
        percent = round(top["total"] / float(total) * 100) if total else 0
        tips.append(f"Your top spending is {top['name']} ({percent}% of this month).")
    if last_total > 0:
        if total > last_total:
            tips.append(f"You already spent more than last month (Rs {last_total}).")
        else:
            tips.append("Good! You are spending less than last month so far.")

    budget = getattr(user, "budget", None)
    budget_percent, alert = None, None
    if budget:
        limit = budget.monthly_limit
        budget_percent = min(int(total / limit * 100), 100) if limit else 0
        if total >= limit:
            alert = "Danger: You crossed your monthly budget!"
        elif forecast > limit:
            alert = "Warning: At this speed you will cross your budget this month."
        elif total >= limit * Decimal("0.8"):
            alert = "Careful: You used more than 80% of your budget."

    return {
        "total": total, "last_total": last_total, "forecast": round(forecast, 2),
        "cat_data": cat_data, "tips": tips, "budget": budget,
        "budget_percent": budget_percent, "alert": alert,
    }
