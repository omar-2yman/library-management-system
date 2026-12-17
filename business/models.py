"""Business Objects tier (Report Chapter 7, class diagram, and Section 9.5).

Each class here is a class from the domain model. The method names
(canBorrow, isAvailable, setStatus, isLate, calculateFine, getBook)
are the same names used in the sequence diagrams of Chapter 9.
"""
from datetime import date, timedelta

import config


def to_date(value):
    """The database stores dates as text (YYYY-MM-DD); turn them into date objects."""
    if value is None or isinstance(value, date):
        return value
    return date.fromisoformat(value)


class Library:
    def __init__(self, name=config.LIBRARY_NAME, address="Tanta University"):
        self.name = name
        self.address = address


class Book:
    AVAILABLE, ON_LOAN, LOST, REMOVED = "available", "on loan", "lost", "removed"

    def __init__(self, bookId=None, isbn="", title="", author="", subject="", status=AVAILABLE):
        self.bookId = bookId
        self.isbn = isbn
        self.title = title
        self.author = author
        self.subject = subject
        self.status = status

    def isAvailable(self):
        return self.status == Book.AVAILABLE

    def setStatus(self, status):
        # Information hiding: other classes change the status only through this method.
        if status not in (Book.AVAILABLE, Book.ON_LOAN, Book.LOST, Book.REMOVED):
            raise ValueError("Unknown book status: " + status)
        self.status = status


class Member:
    ACTIVE, INACTIVE = "active", "inactive"

    def __init__(self, memberId, name="", phone="", joinDate=None, status=ACTIVE):
        self.memberId = memberId          # the faculty ID-card number (R16)
        self.name = name
        self.phone = phone
        self.joinDate = to_date(joinDate) or date.today()
        self.status = status
        # filled by DBMgr when the member is loaded
        self.openLoanCount = 0
        self.unpaidFineTotal = 0

    def canBorrow(self):
        """R7: active, fewer than MAX_LOANS books, and no unpaid fine."""
        return self.whyNot() is None

    def whyNot(self):
        """The reason a member cannot borrow (None when he or she can)."""
        if self.status != Member.ACTIVE:
            return "This membership is not active."
        if self.openLoanCount >= config.MAX_LOANS:
            return f"The member already has {config.MAX_LOANS} books on loan."
        if self.unpaidFineTotal > 0:
            return f"The member has an unpaid fine of {self.unpaidFineTotal:g} EGP."
        return None


class Loan:
    """Association class between Member and Book (Report Section 7.3)."""

    def __init__(self, member, book, loanDate=None, dueDate=None, returnDate=None, loanId=None, librarianId=None):
        self.loanId = loanId
        self.member = member
        self.book = book
        self.librarianId = librarianId
        self.loanDate = to_date(loanDate) or date.today()
        self.dueDate = to_date(dueDate) or self.loanDate + timedelta(days=config.LOAN_DAYS)
        self.returnDate = to_date(returnDate)

    def getBook(self):
        return self.book

    def setReturnDate(self, d):
        self.returnDate = d

    def daysLate(self):
        end = self.returnDate or date.today()
        return max(0, (end - self.dueDate).days)

    def isLate(self):
        return self.daysLate() > 0

    def calculateFine(self):
        return Fine(loan=self, amount=self.daysLate() * config.FINE_PER_DAY)


class Fine:
    def __init__(self, loan=None, amount=0, isPaid=False, paymentDate=None, fineId=None):
        self.fineId = fineId
        self.loan = loan
        self.amount = amount
        self.isPaid = bool(isPaid)
        self.paymentDate = to_date(paymentDate)

    def pay(self):
        self.isPaid = True
        self.paymentDate = date.today()


class Reservation:
    WAITING, DONE, CANCELLED = "waiting", "done", "cancelled"

    def __init__(self, member, book, reservationDate=None, status=WAITING, reservationId=None):
        self.reservationId = reservationId
        self.member = member
        self.book = book
        self.reservationDate = to_date(reservationDate) or date.today()
        self.status = status


class Staff:
    """Abstract class: a staff member is always a Librarian or a Manager."""
    role = None

    def __init__(self, staffId, name, username, password):
        self.staffId = staffId
        self.name = name
        self.username = username
        self.password = password        # stored as a hash, never as plain text


class Librarian(Staff):
    role = "librarian"


class Manager(Staff):
    role = "manager"
