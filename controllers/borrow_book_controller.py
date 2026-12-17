"""UC3 Borrow Book (R5, R6, R7). Sequence diagram: Report Figure 9.2."""
from datetime import date, timedelta

import config
from business.models import Book, Loan, Reservation
from controllers import db, Result


class BorrowBookController:
    def check(self, memberId, bookId):
        """Step 3 of the expanded use case: show member, loans, book and due date."""
        m = db.getMember(memberId or "")
        b = db.getBook(bookId or "")
        if m is None:
            return Result(False, "No member with this ID-card number.")
        if b is None or b.status == Book.REMOVED:
            return Result(False, "No book with this ID.")
        res = db.hasReservation(b.bookId)
        problem = m.whyNot()
        if b.status == Book.LOST:
            problem = "This book is marked as lost."
        elif b.status == Book.ON_LOAN:
            holder = db.getOpenLoan(b.bookId)
            if holder and holder.member.memberId == m.memberId:
                problem = f"{m.name} already has this book."
            else:
                problem = None  # the page offers Reserve instead (UC8 extends UC3)
        elif res and res.member.memberId != m.memberId:
            problem = f"This book is reserved for {res.member.name}."
        return Result(True, member=m, book=b, loans=db.getOpenLoansOfMember(m.memberId),
                      dueDate=date.today() + timedelta(days=config.LOAN_DAYS),
                      problem=problem, reservation=res)

    def borrow(self, memberId, bookId, librarianId=None):
        """Step 5: Confirm Loan. Same order of messages as Figure 9.2."""
        m = db.getMember(memberId)
        b = db.getBook(bookId)
        if m is None or b is None:
            return Result(False, "Member or book not found.")
        ok1 = m.canBorrow()
        ok2 = b.isAvailable()
        res = db.hasReservation(b.bookId)
        if res and res.member.memberId != m.memberId:
            return Result(False, f"This book is reserved for {res.member.name}.")
        if not (ok1 and ok2):
            return Result(False, m.whyNot() or f"The book is {b.status}.")
        l = Loan(m, b, librarianId=librarianId)
        b.setStatus(Book.ON_LOAN)
        db.save(l)
        db.save(b)
        if res:  # the member who reserved it has now borrowed it
            res.status = Reservation.DONE
            db.save(res)
        return Result(True, "Loan recorded.", loan=l, dueDate=l.dueDate)
