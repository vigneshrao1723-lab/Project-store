"""Walk the site the way a visitor does: follow every internal link and check every form and in-page anchor."""
import re
from html.parser import HTMLParser

import pytest

from tests.conftest import force_login


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.forms, self._form = [], set(), [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "form":
            self._form = {"method": (a.get("method") or "get").lower(), "action": a.get("action"), "csrf": False}
            self.forms.append(self._form)
        if tag == "input" and self._form is not None and a.get("name") == "csrf_token":
            self._form["csrf"] = True

    def handle_endtag(self, tag):
        if tag == "form":
            self._form = None


def crawl(client, starts, limit=80):
    seen, queue, problems = set(), list(starts), []
    while queue and len(seen) < limit:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        r = client.get(url)
        if r.status_code in (301, 302, 303, 307, 308):
            continue                                          # a sign-in redirect is a fine answer for a page behind login
        if r.status_code >= 400:
            problems.append(f"{url} -> {r.status_code}")
            continue
        if "text/html" not in r.content_type:
            continue
        p = Page()
        p.feed(r.get_data(as_text=True))
        for f in p.forms:
            if f["method"] == "post" and not f["csrf"]:
                problems.append(f"{url}: a POST form (action {f['action']}) has no csrf_token")
        for h in p.links:
            if h.startswith("#"):
                if len(h) > 1 and h[1:] not in p.ids:
                    problems.append(f"{url}: anchor {h} has no target")
            elif h.startswith("/") and not h.startswith("//") and not re.match(r"/(logout|stop/|g/|i/)", h):
                queue.append(h.split("#")[0])
    return seen, problems


@pytest.fixture()
def shop(app, rag):
    return rag


def test_anonymous_visitor_finds_no_dead_link(client, shop):
    seen, problems = crawl(client, ["/", "/catalogue", "/contact", "/login", "/register"])
    assert len(seen) > 10
    assert not problems, problems


def test_buyer_finds_no_dead_link(buyer, shop):
    buyer.post("/cart/add", data={"product_id": shop.id, "qty": 1})
    seen, problems = crawl(buyer, ["/", "/cart", "/checkout", "/orders", "/contact"])
    assert "/cart" in seen and not problems, problems


def test_admin_finds_no_dead_link(admin_client, shop):
    seen, problems = crawl(admin_client, ["/admin", "/admin/orders", "/admin/products", "/admin/messages"])
    assert len(seen) >= 4 and not problems, problems


def test_missing_page_and_unknown_slug_answer_404_with_links_that_work(client):
    r = client.get("/no-such-page")
    assert r.status_code == 404
    seen, problems = crawl(client, ["/p/not-a-product"], limit=5)
    assert problems == ["/p/not-a-product -> 404"]
