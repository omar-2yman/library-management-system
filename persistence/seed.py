"""Creates the database the first time the system runs and fills it with sample data.

Dates are built relative to today, so there are always some overdue books,
some books due soon, unpaid fines and a waiting reservation to show in the demo.
Delete persistence/library.db to start again from this sample data.
"""
from datetime import date, timedelta

from werkzeug.security import generate_password_hash

BOOKS = [
    ("Software Engineering", "Ian Sommerville", "Software Engineering"),
    ("Software Engineering: A Practitioner's Approach", "Roger S. Pressman", "Software Engineering"),
    ("Object-Oriented Software Engineering Using UML", "David C. Kung", "Software Engineering"),
    ("Clean Code", "Robert C. Martin", "Software Engineering"),
    ("Design Patterns", "Erich Gamma et al.", "Software Engineering"),
    ("The Mythical Man-Month", "Frederick P. Brooks", "Software Engineering"),
    ("UML Distilled", "Martin Fowler", "Software Engineering"),
    ("Artificial Intelligence: A Modern Approach", "Stuart Russell, Peter Norvig", "Artificial Intelligence"),
    ("Deep Learning", "Ian Goodfellow et al.", "Artificial Intelligence"),
    ("Pattern Recognition and Machine Learning", "Christopher M. Bishop", "Artificial Intelligence"),
    ("Hands-On Machine Learning", "Aurelien Geron", "Artificial Intelligence"),
    ("Speech and Language Processing", "Daniel Jurafsky, James H. Martin", "Artificial Intelligence"),
    ("Reinforcement Learning: An Introduction", "Richard S. Sutton, Andrew G. Barto", "Artificial Intelligence"),
    ("Introduction to Algorithms", "Thomas H. Cormen et al.", "Programming"),
    ("C# Data Structures and Algorithms", "Marcin Jamro", "Programming"),
    ("The C Programming Language", "Brian W. Kernighan, Dennis M. Ritchie", "Programming"),
    ("Python Crash Course", "Eric Matthes", "Programming"),
    ("Structure and Interpretation of Computer Programs", "Harold Abelson, Gerald J. Sussman", "Programming"),
    ("Database System Concepts", "Abraham Silberschatz et al.", "Databases"),
    ("Fundamentals of Database Systems", "Ramez Elmasri, Shamkant Navathe", "Databases"),
    ("Computer Networking: A Top-Down Approach", "James F. Kurose, Keith W. Ross", "Networks"),
    ("Computer Networks", "Andrew S. Tanenbaum", "Networks"),
    ("Operating System Concepts", "Abraham Silberschatz et al.", "Operating Systems"),
    ("Modern Operating Systems", "Andrew S. Tanenbaum", "Operating Systems"),
    ("Digital Design", "M. Morris Mano", "Electronics"),
    ("Microelectronic Circuits", "Adel S. Sedra, Kenneth C. Smith", "Electronics"),
    ("The Art of Electronics", "Paul Horowitz, Winfield Hill", "Electronics"),
    ("Modern Control Engineering", "Katsuhiko Ogata", "Control"),
    ("Feedback Control of Dynamic Systems", "Gene F. Franklin et al.", "Control"),
    ("Signals and Systems", "Alan V. Oppenheim, Alan S. Willsky", "Signals"),
    ("Digital Signal Processing", "John G. Proakis, Dimitris G. Manolakis", "Signals"),
    ("Advanced Engineering Mathematics", "Erwin Kreyszig", "Mathematics"),
    ("Linear Algebra and Its Applications", "Gilbert Strang", "Mathematics"),
    ("Probability and Statistics for Engineers", "Ronald E. Walpole et al.", "Mathematics"),
    ("Calculus", "James Stewart", "Mathematics"),
    ("Computer Organization and Design", "David A. Patterson, John L. Hennessy", "Computer Architecture"),
    ("Embedded Systems: Introduction to ARM Cortex-M", "Jonathan W. Valvano", "Electronics"),
    ("Engineering Ethics", "Charles B. Fleddermann", "General"),
    ("Technical Writing for Engineers", "Mike Markel", "General"),
    ("How to Read a Book", "Mortimer J. Adler, Charles Van Doren", "General"),
]

MEMBERS = [
    ("2021001045", "Omar Ayman Khalil", "01012345678"),
    ("2021001102", "Maryam Amgad Salama", "01123456789"),
    ("2021001177", "Adham Tarek El-Zarkany", "01234567890"),
    ("2021001230", "Alia Tarek Sobh", "01098765432"),
    ("2021001288", "Hana Abdelmoneim Ibrahim", "01187654321"),
    ("2021001319", "Yasmine Yousry Zidan", "01276543210"),
    ("2021001364", "Abdallah Mohamed Zayed", "01555512345"),
    ("2021001401", "Mohamed Tamer El-Oweishy", "01066677788"),
    ("2022000512", "Nour El-Din Hassan", "01011122233"),
    ("2022000587", "Salma Mostafa Fathy", "01144455566"),
    ("2022000633", "Karim Adel Shehata", "01277788899"),
    ("2022000690", "Farida Hesham Lotfy", "01522233344"),
    ("2023000114", "Youssef Ali Ragab", "01033344455"),
    ("2023000158", "Rana Sameh Abdelaziz", "01166655544"),
]


def seed(db):
    con = db._conn()
    if con.execute("SELECT COUNT(*) FROM staff").fetchone()[0]:
        con.close()
        return
    today = date.today()
    d = lambda n: (today + timedelta(days=n)).isoformat()

    con.executemany("INSERT INTO staff (name, username, password_hash, role) VALUES (?,?,?,?)", [
        ("Mrs. Samia Fouad", "librarian", generate_password_hash("lib123"), "librarian"),
        ("Dr. Ahmed Nabil", "manager", generate_password_hash("man123"), "manager"),
    ])
    for i, (t, a, s) in enumerate(BOOKS, 1):
        con.execute("INSERT INTO book (isbn, title, author, subject, status) VALUES (?,?,?,?, 'available')",
                    (f"978-977-00-{i:04d}", t, a, s))
    for k, (mid, name, phone) in enumerate(MEMBERS):
        con.execute("INSERT INTO member VALUES (?,?,?,?, 'active')", (mid, name, phone, d(-300 + k * 15)))
    con.execute("UPDATE member SET status = 'inactive' WHERE member_id = '2023000158'")

    def loan(member, book, start, returned=None):
        due = d(start + 14)
        cur = con.execute("INSERT INTO loan (member_id, book_id, librarian_id, loan_date, due_date, return_date) "
                          "VALUES (?,?,1,?,?,?)", (member, book, d(start), due, d(returned) if returned is not None else None))
        if returned is None:
            con.execute("UPDATE book SET status = 'on loan' WHERE book_id = ?", (book,))
        return cur.lastrowid

    # open loans: on time, due soon, and overdue
    loan("2021001045", 1, -3)
    loan("2021001045", 8, -12)            # due in 2 days
    loan("2021001102", 9, -5)
    loan("2021001177", 14, -20)           # 6 days late
    loan("2021001230", 21, -25)           # 11 days late
    loan("2022000512", 25, -16)           # 2 days late
    loan("2022000587", 3, -13)            # due tomorrow
    loan("2022000633", 32, -9)
    loan("2021001364", 19, -30)           # 16 days late
    # returned loans (history), one of them late with an unpaid fine
    loan("2021001102", 4, -40, -28)
    loan("2021001288", 10, -35, -22)
    late = loan("2021001319", 23, -45, -24)   # returned 7 days late
    con.execute("INSERT INTO fine (loan_id, amount, is_paid) VALUES (?, 7, 0)", (late,))
    paid = loan("2021001401", 30, -60, -41)   # returned 5 days late, fine paid
    con.execute("INSERT INTO fine (loan_id, amount, is_paid, payment_date) VALUES (?, 5, 1, ?)", (paid, d(-41)))
    loan("2022000690", 15, -10, -2)
    loan("2021001045", 33, -2, -1)
    # a lost book
    loan("2021001401", 27, -90, None)
    con.execute("UPDATE loan SET return_date = ? WHERE book_id = 27", (d(-70),))
    con.execute("UPDATE book SET status = 'lost' WHERE book_id = 27")
    # a waiting reservation on a book that is on loan
    con.execute("INSERT INTO reservation (member_id, book_id, reservation_date, status) VALUES (?, 14, ?, 'waiting')",
                ("2022000690", d(-4)))
    con.commit()
    con.close()
