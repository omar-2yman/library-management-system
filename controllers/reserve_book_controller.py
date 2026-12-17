"""UC8 Reserve Book (R9). Extends UC3: only for a book that is on loan."""
from business.models import Book, Reservation
from controllers import db, Result


class ReserveBookController:
    def reserve(self, memberId, bookId):
        m = db.getMember(memberId)
        b = db.getBook(bookId)
        if m is None or b is None:
            return Result(False, "Member or book not found.")
        if b.status != Book.ON_LOAN:
            return Result(False, "Only a book that is on loan can be reserved.")
        loan = db.getOpenLoan(b.bookId)
        if loan and loan.member.memberId == m.memberId:
            return Result(False, f"{m.name} already has this book.")
        if db.hasReservation(b.bookId):
            return Result(False, "This book already has a waiting reservation.")
        r = db.save(Reservation(m, b))
        return Result(True, f"Book reserved for {m.name}.", reservation=r)
