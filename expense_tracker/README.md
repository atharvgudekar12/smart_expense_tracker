# SmartSpend AI - Smart Expense Tracker (Django + MySQL)

## Setup (step by step)
1. Install Python 3.10+ and MySQL.
2. Create the database: open MySQL and run `database.sql`
   (or: CREATE DATABASE expense_db;)
3. Open `config/settings.py` and put your MySQL USER and PASSWORD.
4. In the project folder run:
       python -m venv venv
       venv\Scripts\activate          (Windows)   |  source venv/bin/activate (Mac/Linux)
       pip install -r requirements.txt
       python manage.py makemigrations tracker
       python manage.py migrate
       python manage.py runserver
5. Open http://127.0.0.1:8000 -> Register -> Add expenses.

Tip: if `pip install mysqlclient` fails on Windows, run `pip install pymysql`
and add these 2 lines at the top of config/__init__.py:
       import pymysql
       pymysql.install_as_MySQLdb()

Quick test without MySQL (SQLite):  set USE_SQLITE=1 before running migrate/runserver.
