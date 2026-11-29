from __future__ import annotations


def paginate(items: list, page: int = 1, page_size: int = 20) -> dict:
    page = max(1, page)
    page_size = max(1, min(100, page_size))
    total_items = len(items)
    total_pages = (total_items + page_size - 1) // page_size if total_items else 0
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "items": items[start:end],
        "page": page,
        "pageSize": page_size,
        "totalItems": total_items,
        "totalPages": total_pages,
    }
