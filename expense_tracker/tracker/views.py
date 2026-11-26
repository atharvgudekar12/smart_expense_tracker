from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404

from .ai import ensure_categories, predict_category, get_insights
from .forms import ExpenseForm, BudgetForm
from .models import Expense, Category, Budget


def register(request):
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("dashboard")
    return render(request, "register.html", {"form": form})


@login_required
def dashboard(request):
    data = get_insights(request.user)
    data["recent"] = Expense.objects.filter(user=request.user)[:5]
    return render(request, "dashboard.html", data)


@login_required
def expense_list(request):
    ensure_categories()
    expenses = Expense.objects.filter(user=request.user)
    cat_id = request.GET.get("category")
    search = request.GET.get("q")
    if cat_id:
        expenses = expenses.filter(category_id=cat_id)
    if search:
        expenses = expenses.filter(title__icontains=search)
    return render(request, "expense_list.html", {
        "expenses": expenses, "categories": Category.objects.all(),
        "selected": cat_id, "q": search or "",
    })


@login_required
def add_expense(request):
    ensure_categories()
    form = ExpenseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        expense = form.save(commit=False)
        expense.user = request.user
        if not expense.category:                      # AI chooses the category
            expense.category = predict_category(request.user, expense.title)
            messages.info(request, f"AI chose category: {expense.category.name}")
        expense.save()
        messages.success(request, "Expense added!")
        return redirect("expense_list")
    return render(request, "expense_form.html", {"form": form, "heading": "Add Expense"})


@login_required
def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    form = ExpenseForm(request.POST or None, instance=expense)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        if not updated.category:
            updated.category = predict_category(request.user, updated.title)
        updated.save()
        messages.success(request, "Expense updated!")
        return redirect("expense_list")
    return render(request, "expense_form.html", {"form": form, "heading": "Edit Expense"})


@login_required
def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Expense deleted.")
        return redirect("expense_list")
    return render(request, "confirm_delete.html", {"expense": expense})


@login_required
def set_budget(request):
    budget = Budget.objects.filter(user=request.user).first()
    form = BudgetForm(request.POST or None, instance=budget)
    if request.method == "POST" and form.is_valid():
        b = form.save(commit=False)
        b.user = request.user
        b.save()
        messages.success(request, "Budget saved!")
        return redirect("dashboard")
    return render(request, "budget.html", {"form": form})


@login_required
def suggest_category(request):
    """Called by JavaScript while typing the title."""
    title = request.GET.get("title", "").strip()
    if not title:
        return JsonResponse({"category_id": None})
    category = predict_category(request.user, title)
    return JsonResponse({"category_id": category.id, "category": category.name})
