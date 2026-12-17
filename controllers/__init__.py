"""Controller tier: one controller for each use case (Report Section 6.3).

A controller receives the request from a page, works with the business
objects and DBMgr, and returns the result to the page.
"""
from persistence.dbmgr import DBMgr

db = DBMgr()


class Result:
    """What a controller gives back to a page: ok/not ok, a message and any data."""

    def __init__(self, ok, message="", **data):
        self.ok = ok
        self.message = message
        self.data = data

    def __getattr__(self, name):
        try:
            return self.data[name]
        except KeyError:
            raise AttributeError(name)
