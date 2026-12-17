"""Persistence tier (Report Section 6.3).

DBMgr is the ONLY class that reads and writes the database.
Pages and controllers never write SQL, so if the database changes,
only this file changes (low coupling).
"""
import os
import sqlite3
from datetime import date

import config
from business.models import Book, Member, Loan, Fine, Reservation, Librarian, Manager

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE, config.DB_FILE)

SCHEMA = """
CREATE TABLE IF NOT EXISTS staff (
    staff_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('librarian', 'manager'))
);
CREATE TABLE IF NOT EXISTS member (
    member_id  TEXT PRIMARY KEY,           -- faculty ID-card number (R16)
    name       TEXT NOT NULL,
    phone      TEXT,
    join_date  TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'active'
);
CREATE TABLE IF NOT EXISTS book (
    book_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn     TEXT,
    title    TEXT NOT NULL,
    author   TEXT NOT NULL,
    subject  TEXT NOT NULL,
    status   TEXT NOT NULL DEFAULT 'available'
);
CREATE TABLE IF NOT EXISTS loan (
    loan_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id    TEXT NOT NULL REFERENCES member(member_id),
    book_id      INTEGER NOT NULL REFERENCES book(book_id),
    librarian_id INTEGER REFERENCES staff(staff_id),
    loan_date    TEXT NOT NULL,
    due_date     TEXT NOT NULL,
    return_date  TEXT
);
CREATE TABLE IF NOT EXISTS fine (
    fine_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id      INTEGER NOT NULL UNIQUE REFERENCES loan(loan_id),
    amount       REAL NOT NULL,
    is_paid      INTEGER NOT NULL DEFAULT 0,
    payment_date TEXT
);
CREATE TABLE IF NOT EXISTS reservation (
    reservation_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id        TEXT NOT NULL REFERENCES member(member_id),
    book_id          INTEGER NOT NULL REFERENCES book(book_id),
    reservation_date TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'waiting'
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
"""


def _d(x):
    return x.isoformat() if isinstance(x, date) else x


class DBMgr:
    def __init__(self, path=DB_PATH):
        self.path = path

    def _conn(self):
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        return con

    def createTables(self):
        with self._conn() as con:
            con.executescript(SCHEMA)

    # ---------------- staff ----------------
    def getStaffByUsername(self, username):
        with self._conn() as con:
            r = con.execute("SELECT * FROM staff WHERE username = ?", (username,)).fetchone()
        if not r:
            return None
        cls = Librarian if r["role"] == "librarian" else Manager
        return cls(r["staff_id"], r["name"], r["username"], r["password_hash"])

    # ---------------- members ----------------
    def _member(self, con, r):
        m = Member(r["member_id"], r["name"], r["phone"], r["join_date"], r["status"])
        m.openLoanCount = con.execute(
            "SELECT COUNT(*) FROM loan WHERE member_id = ? AND return_date IS NULL", (m.memberId,)).fetchone()[0]
        m.unpaidFineTotal = con.execute(
            "SELECT COALESCE(SUM(f.amount), 0) FROM fine f JOIN loan l ON l.loan_id = f.loan_id "
            "WHERE l.member_id = ? AND f.is_paid = 0", (m.memberId,)).fetchone()[0]
        return m

    def getMember(self, memberId):
        with self._conn() as con:
            r = con.execute("SELECT * FROM member WHERE member_id = ?", (memberId.strip(),)).fetchone()
            return self._member(con, r) if r else None

    def findMembers(self, text):
        like = f"%{text.strip()}%"
        with self._conn() as con:
            rows = con.execute("SELECT * FROM member WHERE member_id LIKE ? OR name LIKE ? ORDER BY name LIMIT 30",
                               (like, like)).fetchall()
            return [self._member(con, r) for r in rows]

    def recentMembers(self, limit=8):
        with self._conn() as con:
            rows = con.execute("SELECT * FROM member ORDER BY join_date DESC, name LIMIT ?", (limit,)).fetchall()
            return [self._member(con, r) for r in rows]

    # ---------------- books ----------------
    @staticmethod
    def _book(r):
        return Book(r["book_id"], r["isbn"], r["title"], r["author"], r["subject"], r["status"])

    def getBook(self, bookId):
        try:
            bid = int(str(bookId).strip())
        except ValueError:
            return None
        with self._conn() as con:
            r = con.execute("SELECT * FROM book WHERE book_id = ?", (bid,)).fetchone()
        return self._book(r) if r else None

    def findBooks(self, searchType, text, includeHidden=False):
        """UC1: search by title, author or subject (R1)."""
        column = {"title": "title", "author": "author", "subject": "subject"}.get(searchType, "title")
        hidden = "" if includeHidden else "AND status != 'removed'"
        with self._conn() as con:
            rows = con.execute(f"SELECT * FROM book WHERE {column} LIKE ? {hidden} ORDER BY title LIMIT 60",
                               (f"%{text.strip()}%",)).fetchall()
        return [self._book(r) for r in rows]

    def findBooksAny(self, text):
        """Librarian search on the Books page: ID, title, author or subject."""
        t = text.strip()
        like = f"%{t}%"
        with self._conn() as con:
            rows = con.execute("SELECT * FROM book WHERE status != 'removed' AND "
                               "(CAST(book_id AS TEXT) = ? OR title LIKE ? OR author LIKE ? OR subject LIKE ? OR isbn = ?) "
                               "ORDER BY title LIMIT 40", (t, like, like, like, t)).fetchall()
        return [self._book(r) for r in rows]

    def listSubjects(self):
        with self._conn() as con:
            return [r[0] for r in con.execute(
                "SELECT subject FROM book WHERE status != 'removed' GROUP BY subject ORDER BY COUNT(*) DESC").fetchall()]

    # ---------------- loans ----------------
    def _loan(self, con, r):
        member = self._member(con, con.execute("SELECT * FROM member WHERE member_id = ?", (r["member_id"],)).fetchone())
        book = self._book(con.execute("SELECT * FROM book WHERE book_id = ?", (r["book_id"],)).fetchone())
        return Loan(member, book, r["loan_date"], r["due_date"], r["return_date"], r["loan_id"], r["librarian_id"])

    def getOpenLoan(self, bookId):
        with self._conn() as con:
            r = con.execute("SELECT * FROM loan WHERE book_id = ? AND return_date IS NULL", (bookId,)).fetchone()
            return self._loan(con, r) if r else None

    def getOpenLoansOfMember(self, memberId):
        with self._conn() as con:
            rows = con.execute("SELECT * FROM loan WHERE member_id = ? AND return_date IS NULL ORDER BY due_date",
                               (memberId,)).fetchall()
            return [self._loan(con, r) for r in rows]

    def getOverdueLoans(self):
        with self._conn() as con:
            rows = con.execute("SELECT * FROM loan WHERE return_date IS NULL AND due_date < ? ORDER BY due_date",
                               (date.today().isoformat(),)).fetchall()
            return [self._loan(con, r) for r in rows]

    def getLoansDueSoon(self, days=3):
        today = date.today()
        with self._conn() as con:
            rows = con.execute("SELECT * FROM loan WHERE return_date IS NULL AND due_date >= ? "
                               "AND julianday(due_date) - julianday(?) <= ? ORDER BY due_date",
                               (today.isoformat(), today.isoformat(), days)).fetchall()
            return [self._loan(con, r) for r in rows]

    def getRecentActivity(self, limit=7):
        with self._conn() as con:
            rows = con.execute("""
                SELECT 'borrowed' AS kind, l.loan_date AS day, m.name AS who, b.title AS what, l.loan_id AS k
                  FROM loan l JOIN member m ON m.member_id = l.member_id JOIN book b ON b.book_id = l.book_id
                UNION ALL
                SELECT 'returned', l.return_date, m.name, b.title, l.loan_id
                  FROM loan l JOIN member m ON m.member_id = l.member_id JOIN book b ON b.book_id = l.book_id
                 WHERE l.return_date IS NOT NULL
                ORDER BY day DESC, k DESC LIMIT ?""", (limit,)).fetchall()
        return [dict(r) for r in rows]

    # ---------------- fines ----------------
    def getUnpaidFines(self, memberId):
        with self._conn() as con:
            rows = con.execute("SELECT f.*, l.* FROM fine f JOIN loan l ON l.loan_id = f.loan_id "
                               "WHERE l.member_id = ? AND f.is_paid = 0 ORDER BY l.due_date", (memberId,)).fetchall()
            return [Fine(self._loan(con, r), r["amount"], r["is_paid"], r["payment_date"], r["fine_id"]) for r in rows]

    def getFine(self, fineId):
        with self._conn() as con:
            r = con.execute("SELECT f.*, l.* FROM fine f JOIN loan l ON l.loan_id = f.loan_id WHERE f.fine_id = ?",
                            (fineId,)).fetchone()
            return Fine(self._loan(con, r), r["amount"], r["is_paid"], r["payment_date"], r["fine_id"]) if r else None

    # ---------------- reservations ----------------
    def hasReservation(self, bookId):
        """Returns the waiting Reservation of the book, or None."""
        with self._conn() as con:
            r = con.execute("SELECT * FROM reservation WHERE book_id = ? AND status = 'waiting' "
                            "ORDER BY reservation_date LIMIT 1", (bookId,)).fetchone()
            if not r:
                return None
            member = self._member(con, con.execute("SELECT * FROM member WHERE member_id = ?", (r["member_id"],)).fetchone())
        return Reservation(member, self.getBook(r["book_id"]), r["reservation_date"], r["status"], r["reservation_id"])

    def getWaitingReservations(self):
        with self._conn() as con:
            ids = [r[0] for r in con.execute(
                "SELECT book_id FROM reservation WHERE status = 'waiting' ORDER BY reservation_date").fetchall()]
        return [self.hasReservation(i) for i in ids]

    # ---------------- reports ----------------
    def getLostBooks(self):
        with self._conn() as con:
            rows = con.execute("""
                SELECT b.*, (SELECT m.name FROM loan l JOIN member m ON m.member_id = l.member_id
                              WHERE l.book_id = b.book_id ORDER BY l.loan_date DESC LIMIT 1) AS last_member
                  FROM book b WHERE b.status = 'lost' ORDER BY b.title""").fetchall()
        out = []
        for r in rows:
            b = self._book(r)
            b.lastMember = r["last_member"]
            out.append(b)
        return out

    def getStats(self):
        today = date.today().isoformat()
        with self._conn() as con:
            q = lambda sql, *a: con.execute(sql, a).fetchone()[0]
            return {
                "books": q("SELECT COUNT(*) FROM book WHERE status != 'removed'"),
                "available": q("SELECT COUNT(*) FROM book WHERE status = 'available'"),
                "on_loan": q("SELECT COUNT(*) FROM book WHERE status = 'on loan'"),
                "lost": q("SELECT COUNT(*) FROM book WHERE status = 'lost'"),
                "members": q("SELECT COUNT(*) FROM member WHERE status = 'active'"),
                "overdue": q("SELECT COUNT(*) FROM loan WHERE return_date IS NULL AND due_date < ?", today),
                "unpaid": q("SELECT COALESCE(SUM(amount), 0) FROM fine WHERE is_paid = 0"),
                "loans_today": q("SELECT COUNT(*) FROM loan WHERE loan_date = ?", today),
                "returns_today": q("SELECT COUNT(*) FROM loan WHERE return_date = ?", today),
                "reservations": q("SELECT COUNT(*) FROM reservation WHERE status = 'waiting'"),
            }

    # ---------------- meta (backup date) ----------------
    def getMeta(self, key):
        with self._conn() as con:
            r = con.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return r[0] if r else None

    def setMeta(self, key, value):
        with self._conn() as con:
            con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, value))

    # ---------------- save (one method for all objects) ----------------
    def save(self, obj):
        with self._conn() as con:
            if isinstance(obj, Book):
                if obj.bookId is None:
                    cur = con.execute("INSERT INTO book (isbn, title, author, subject, status) VALUES (?,?,?,?,?)",
                                      (obj.isbn, obj.title, obj.author, obj.subject, obj.status))
                    obj.bookId = cur.lastrowid
                else:
                    con.execute("UPDATE book SET isbn=?, title=?, author=?, subject=?, status=? WHERE book_id=?",
                                (obj.isbn, obj.title, obj.author, obj.subject, obj.status, obj.bookId))
            elif isinstance(obj, Member):
                con.execute("INSERT INTO member (member_id, name, phone, join_date, status) VALUES (?,?,?,?,?) "
                            "ON CONFLICT(member_id) DO UPDATE SET name=excluded.name, phone=excluded.phone, "
                            "status=excluded.status",
                            (obj.memberId, obj.name, obj.phone, _d(obj.joinDate), obj.status))
            elif isinstance(obj, Loan):
                if obj.loanId is None:
                    cur = con.execute("INSERT INTO loan (member_id, book_id, librarian_id, loan_date, due_date, return_date) "
                                      "VALUES (?,?,?,?,?,?)",
                                      (obj.member.memberId, obj.book.bookId, obj.librarianId,
                                       _d(obj.loanDate), _d(obj.dueDate), _d(obj.returnDate)))
                    obj.loanId = cur.lastrowid
                else:
                    con.execute("UPDATE loan SET return_date=? WHERE loan_id=?", (_d(obj.returnDate), obj.loanId))
            elif isinstance(obj, Fine):
                if obj.fineId is None:
                    cur = con.execute("INSERT INTO fine (loan_id, amount, is_paid, payment_date) VALUES (?,?,?,?)",
                                      (obj.loan.loanId, obj.amount, int(obj.isPaid), _d(obj.paymentDate)))
                    obj.fineId = cur.lastrowid
                else:
                    con.execute("UPDATE fine SET is_paid=?, payment_date=? WHERE fine_id=?",
                                (int(obj.isPaid), _d(obj.paymentDate), obj.fineId))
            elif isinstance(obj, Reservation):
                if obj.reservationId is None:
                    cur = con.execute("INSERT INTO reservation (member_id, book_id, reservation_date, status) VALUES (?,?,?,?)",
                                      (obj.member.memberId, obj.book.bookId, _d(obj.reservationDate), obj.status))
                    obj.reservationId = cur.lastrowid
                else:
                    con.execute("UPDATE reservation SET status=? WHERE reservation_id=?", (obj.status, obj.reservationId))
            else:
                raise TypeError("DBMgr cannot save " + type(obj).__name__)
        return obj
