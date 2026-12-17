"""Login (not a use case: it is a step done once before the real work, Report Chapter 5)."""
from werkzeug.security import check_password_hash

from controllers import db, Result


class LoginController:
    def login(self, username, password):
        staff = db.getStaffByUsername(username.strip().lower())
        if staff is None or not check_password_hash(staff.password, password):
            return Result(False, "Wrong username or password.")
        return Result(True, f"Welcome, {staff.name}.", staff=staff)
