"""UC4 Return Book (R8, R11). Includes Calculate Fine. Sequence diagram: Report Figure 9.3."""
from datetime import date

from business.models import Book
from controllers import db, Result


class ReturnBookController:
    def find(self, bookId):
        """Step 3: show the loan details and the fine before confirming."""
        b = db.getBook(bookId or "")
        if b is None:
            return Result(False, "No book with this ID.")
        l = db.getOpenLoan(b.bookId)
        if l is None:
            return Result(False, f"\"{b.title}\" is not on loan.")
        return Result(True, loan=l, fine=l.calculateFine().amount)

    def returnBook(self, bookId):
        """Step 5: Confirm Return. Same order of messages as Figure 9.3."""
        l = db.getOpenLoan(int(bookId))
        if l is None:
            return Result(False, "This book is not on loan.")
        l.setReturnDate(date.today())
        late = l.isLate()
        f = None
        if late:
            f = l.calculateFine()
            db.save(l)          # the loan must exist before its fine
            db.save(f)
        b = l.getBook()
        b.setStatus(Book.AVAILABLE)
        db.save(l)
        db.save(b)
        reserved = db.hasReservation(b.bookId)
        return Result(True, "Book returned.", loan=l, fine=f, reserved=reserved)
