"""Library Management System - Team Spark.

Run:  python app.py   then open http://127.0.0.1:5000

This file only connects each page (GUI tier) to its controller (Controller tier).
It has no business rules and no SQL (separation of concern, Report Section 6.2).
"""
from datetime import date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify

import config
from controllers import db
from controllers.login_controller import LoginController
from controllers.search_catalog_controller import SearchCatalogController
from controllers.manage_member_controller import ManageMemberController
from controllers.borrow_book_controller import BorrowBookController
from controllers.reserve_book_controller import ReserveBookController
from controllers.return_book_controller import ReturnBookController
from controllers.pay_fine_controller import PayFineController
from controllers.manage_books_controller import ManageBooksController
from controllers.overdue_report_controller import OverdueReportController
from controllers.reminder_controller import ReminderController
from controllers.backup_controller import BackupController
from persistence.seed import seed

app = Flask(__name__, template_folder="gui/templates", static_folder="gui/static")
app.secret_key = config.SECRET_KEY

db.createTables()
seed(db)


@app.context_processor
def common():
    return {"today": date.today(), "cfg": config, "user": session.get("user")}


@app.template_filter("nice")
def nice_date(d):
    return d.strftime("%d %b %Y") if d else ""


@app.template_filter("stampdate")
def stamp_date(d):
    return d.strftime("%d %b %Y").upper() if d else ""


def staff_only(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **k):
            user = session.get("user")
            if not user:
                return redirect(url_for("login", next=request.path))
            if roles and user["role"] not in roles:
                flash("That page is not part of your role.", "err")
                return redirect(url_for("home_for_role"))
            return fn(*a, **k)
        return wrapper
    return deco


# ---------------- UC1 Search Catalog (public terminal, no login) ----------------
@app.route("/")
def terminal():
    return render_template("terminal.html", subjects=db.listSubjects()[:8], stats=db.getStats())


@app.route("/api/search")
def api_search():
    books = SearchCatalogController().search(request.args.get("type", "title"), request.args.get("q", ""))
    return jsonify([{"id": b.bookId, "title": b.title, "author": b.author, "subject": b.subject, "status": b.status}
                    for b in books])


# ---------------- Login ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        r = LoginController().login(request.form.get("username", ""), request.form.get("password", ""))
        if not r.ok:
            flash(r.message, "err")
            return render_template("login.html", username=request.form.get("username", ""))
        session["user"] = {"id": r.staff.staffId, "name": r.staff.name, "role": r.staff.role}
        flash(r.message, "ok")
        return redirect(request.args.get("next") or url_for("home_for_role"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("terminal"))


@app.route("/home")
@staff_only()
def home_for_role():
    return redirect(url_for("manager_dashboard" if session["user"]["role"] == "manager" else "dashboard"))


@app.route("/dashboard")
@staff_only("librarian")
def dashboard():
    return render_template("dashboard.html", stats=db.getStats(), overdue=db.getOverdueLoans()[:6],
                           soon=db.getLoansDueSoon(), activity=db.getRecentActivity(),
                           reservations=db.getWaitingReservations(), last_backup=BackupController().lastBackup())


@app.route("/manager")
@staff_only("manager")
def manager_dashboard():
    return render_template("manager.html", stats=db.getStats())


# ---------------- UC2 Manage Member ----------------
@app.route("/members", methods=["GET", "POST"])
@staff_only("librarian")
def members():
    c = ManageMemberController()
    if request.method == "POST":
        action = request.form.get("action")
        if action in ("activate", "deactivate"):
            r = c.setActive(request.form["memberId"], action == "activate")
        else:
            r = c.save(request.form.get("memberId"), request.form.get("name"), request.form.get("phone"),
                       request.form.get("isNew") == "1")
        flash(r.message, "ok" if r.ok else "err")
        if not r.ok and action == "save" and request.form.get("isNew") == "1":
            return render_template("members.html", mode="new", form=request.form, recent=db.recentMembers())
        return redirect(url_for("members", find=request.form.get("memberId", "")))
    if request.args.get("new"):
        return render_template("members.html", mode="new", form={}, recent=db.recentMembers())
    find = request.args.get("find", "").strip()
    result = c.find(find) if find else None
    if result and not result.ok:
        flash(result.message, "err")
    return render_template("members.html", mode="find", find=find, result=result, recent=db.recentMembers())


# ---------------- UC3 Borrow Book (+ UC8 Reserve Book) ----------------
@app.route("/borrow", methods=["GET", "POST"])
@staff_only("librarian")
def borrow():
    c = BorrowBookController()
    memberId = request.values.get("memberId", "").strip()
    bookId = request.values.get("bookId", "").strip()
    if request.method == "POST" and request.form.get("action") == "confirm":
        r = c.borrow(memberId, bookId, session["user"]["id"])
        if r.ok:
            return render_template("borrow.html", done=r)
        flash(r.message, "err")
    if memberId and bookId:
        r = c.check(memberId, bookId)
        if not r.ok:
            flash(r.message, "err")
            return render_template("borrow.html", memberId=memberId, bookId=bookId)
        return render_template("borrow.html", check=r, memberId=memberId, bookId=bookId)
    return render_template("borrow.html", memberId=memberId, bookId=bookId)


@app.route("/reserve", methods=["POST"])
@staff_only("librarian")
def reserve():
    r = ReserveBookController().reserve(request.form["memberId"], request.form["bookId"])
    flash(r.message, "ok" if r.ok else "err")
    return redirect(url_for("borrow"))


# ---------------- UC4 Return Book ----------------
@app.route("/return", methods=["GET", "POST"])
@staff_only("librarian")
def return_book():
    c = ReturnBookController()
    bookId = request.values.get("bookId", "").strip()
    if request.method == "POST":
        r = c.returnBook(bookId)
        if r.ok:
            return render_template("return.html", done=r)
        flash(r.message, "err")
        return redirect(url_for("return_book"))
    if bookId:
        r = c.find(bookId)
        if not r.ok:
            flash(r.message, "err")
            return render_template("return.html", bookId=bookId)
        return render_template("return.html", found=r, bookId=bookId)
    return render_template("return.html", overdue=db.getOverdueLoans()[:5])


# ---------------- UC5 Pay Fine ----------------
@app.route("/fines", methods=["GET", "POST"])
@staff_only("librarian")
def fines():
    c = PayFineController()
    memberId = request.values.get("memberId", "").strip()
    if request.method == "POST":
        r = c.pay(memberId, request.form.getlist("fineId"))
        flash(r.message, "ok" if r.ok else "err")
        return redirect(url_for("fines", memberId=memberId, paid=r.paid if r.ok else None))
    if memberId:
        r = c.show(memberId)
        if not r.ok:
            flash(r.message, "err")
            return render_template("fines.html", memberId=memberId)
        return render_template("fines.html", shown=r, memberId=memberId, paid=request.args.get("paid"))
    return render_template("fines.html")


# ---------------- UC6 Manage Books ----------------
@app.route("/books", methods=["GET", "POST"])
@staff_only("librarian")
def books():
    c = ManageBooksController()
    if request.method == "POST":
        action, bookId = request.form.get("action"), request.form.get("bookId")
        if action == "remove":
            r = c.remove(bookId)
        elif action == "lost":
            r = c.markLost(bookId)
        elif action == "found":
            r = c.markFound(bookId)
        else:
            r = c.save(bookId, request.form.get("isbn"), request.form.get("title"),
                       request.form.get("author"), request.form.get("subject"))
        flash(r.message, "ok" if r.ok else "err")
        if r.ok and action != "remove":
            return redirect(url_for("books", id=r.book.bookId))
        if not r.ok and action == "save" and not bookId:
            return render_template("books.html", mode="new", form=request.form, subjects=db.listSubjects())
        return redirect(url_for("books", find=request.form.get("find", "")))
    if request.args.get("new"):
        return render_template("books.html", mode="new", form={}, subjects=db.listSubjects())
    if request.args.get("id"):
        r = c.get(request.args["id"])
        if r.ok:
            return render_template("books.html", mode="edit", item=r, subjects=db.listSubjects())
        flash(r.message, "err")
    find = request.args.get("find", "").strip()
    result = c.find(find) if find else None
    if result and not result.ok:
        flash(result.message, "err")
    return render_template("books.html", mode="find", find=find, result=result, stats=db.getStats(),
                           subjects=db.listSubjects())


# ---------------- UC7 View Overdue & Lost Books ----------------
@app.route("/reports")
@staff_only("manager", "librarian")
def reports():
    c = OverdueReportController()
    kind = request.args.get("kind", "overdue")
    return render_template("reports.html", kind=kind, overdue=c.overdue() if kind == "overdue" else None,
                           lost=c.lost() if kind == "lost" else None, stats=db.getStats())


# ---------------- UC9 Send Overdue Reminders ----------------
@app.route("/reminders")
@staff_only("librarian")
def reminders():
    return render_template("reminders.html", groups=ReminderController().overdueMembers())


# ---------------- UC10 Daily Backup ----------------
@app.route("/backup", methods=["GET", "POST"])
@staff_only("librarian")
def backup():
    c = BackupController()
    done = c.startBackup() if request.method == "POST" else None
    return render_template("backup.html", last=c.lastBackup(), files=c.listBackups(), done=done)


if __name__ == "__main__":
    print("\n  Library Management System is running.")
    print("  Open  http://127.0.0.1:5000  in your browser.")
    print("  Librarian: librarian / lib123     Manager: manager / man123\n")
    app.run(host="0.0.0.0", port=5000, debug=False)
