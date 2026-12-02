"""The cart works with plain form posts, so a visitor whose script did not load can still add, change and remove."""
from app.extensions import db
from app.models import CartItem


def _qty(user_id, product_id):
    item = db.session.scalar(db.select(CartItem).where(CartItem.user_id == user_id, CartItem.product_id == product_id))
    return item.qty if item else None


def test_product_and_cart_pages_render_real_forms(buyer, rag):
    page = buyer.get(f"/p/{rag.slug}").get_data(as_text=True)
    assert 'action="/cart/add"' in page and 'name="product_id"' in page and 'name="csrf_token"' in page
    buyer.post("/cart/add", data={"product_id": rag.id, "qty": 1})
    cart = buyer.get("/cart").get_data(as_text=True)
    assert 'action="/cart/update"' in cart and 'formaction="/cart/remove"' in cart and 'nojs-only' in cart


def test_add_update_remove_with_plain_posts(buyer, user, rag):
    r = buyer.post("/cart/add", data={"product_id": rag.id, "qty": "2"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/cart")
    assert _qty(user.id, rag.id) == 2
    buyer.post("/cart/add", data={"product_id": rag.id, "qty": "1"})
    assert _qty(user.id, rag.id) == 3                       # add adds
    buyer.post("/cart/update", data={"product_id": rag.id, "qty": "1"})
    assert _qty(user.id, rag.id) == 1                       # update sets
    buyer.post("/cart/remove", data={"product_id": rag.id})
    assert _qty(user.id, rag.id) is None


def test_bad_input_flashes_and_never_errors(buyer, user):
    for path, data in [("/cart/add", {}), ("/cart/add", {"product_id": "abc"}), ("/cart/add", {"product_id": "99999"}),
                       ("/cart/update", {"product_id": "1", "qty": "-4"}), ("/cart/remove", {"product_id": "x"})]:
        r = buyer.post(path, data=data)
        assert r.status_code == 302, (path, data)


def test_posts_need_a_signed_in_user(client, rag):
    for path in ("/cart/add", "/cart/update", "/cart/remove"):
        r = client.post(path, data={"product_id": rag.id, "qty": 1})
        assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_posts_are_csrf_protected(app, user, rag):
    from tests.conftest import force_login
    app.config["WTF_CSRF_ENABLED"] = True
    c = app.test_client()
    force_login(c, user)
    for path in ("/cart/add", "/cart/update", "/cart/remove"):
        assert c.post(path, data={"product_id": rag.id, "qty": 1}).status_code == 400
    assert _qty(user.id, rag.id) is None
