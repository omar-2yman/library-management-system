"""UC6 Manage Books (R2, R13)."""
from business.models import Book
from controllers import db, Result


class ManageBooksController:
    def find(self, text):
        text = (text or "").strip()
        if not text:
            return Result(False, "Type a book ID, title, author or subject.")
        books = db.findBooksAny(text)
        if not books:
            return Result(False, f"No book found for \"{text}\".")
        return Result(True, books=books)

    def get(self, bookId):
        b = db.getBook(bookId)
        if b is None or b.status == Book.REMOVED:
            return Result(False, "Book not found.")
        return Result(True, book=b, loan=db.getOpenLoan(b.bookId))

    def save(self, bookId, isbn, title, author, subject):
        title, author, subject = (title or "").strip(), (author or "").strip(), (subject or "").strip()
        if not title or not author or not subject:
            return Result(False, "Title, author and subject are required.")
        b = db.getBook(bookId) if bookId else Book()
        b.isbn, b.title, b.author, b.subject = (isbn or "").strip(), title, author, subject
        db.save(b)
        return Result(True, "Book saved." if bookId else f"Book added with ID {b.bookId}.", book=b)

    def remove(self, bookId):
        b = db.getBook(bookId)
        if b is None:
            return Result(False, "Book not found.")
        if b.status == Book.ON_LOAN:
            return Result(False, "The book is on loan. It must be returned first.")
        b.setStatus(Book.REMOVED)
        db.save(b)
        return Result(True, f"\"{b.title}\" removed from the catalog.")

    def markLost(self, bookId):
        b = db.getBook(bookId)
        if b is None:
            return Result(False, "Book not found.")
        loan = db.getOpenLoan(b.bookId)
        if loan:  # close the loan; the member pays the book price at the desk (library rule)
            from datetime import date
            loan.setReturnDate(date.today())
            db.save(loan)
        b.setStatus(Book.LOST)
        db.save(b)
        return Result(True, f"\"{b.title}\" marked as lost.", book=b)

    def markFound(self, bookId):
        b = db.getBook(bookId)
        if b is None:
            return Result(False, "Book not found.")
        b.setStatus(Book.AVAILABLE)
        db.save(b)
        return Result(True, f"\"{b.title}\" is back in the catalog.", book=b)
