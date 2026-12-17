"""UC1 Search Catalog (R1, R2). Sequence diagram: Report Figure 9.1."""
from controllers import db


class SearchCatalogController:
    def search(self, searchType, text):
        if not text or len(text.strip()) < 2:
            return []
        return db.findBooks(searchType, text)
