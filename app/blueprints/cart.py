from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..services import cart as cart_svc
from ..validation import INT32_MAX, InputError, whole_number

bp = Blueprint("cart", __name__)


@bp.get("/cart")
@login_required
def view():
    return render_template("cart.html", cart=cart_svc.contents(current_user))


# The three posts below are the plain-form twins of the JSON cart API, so browsing and buying still work when the
# page's script has not loaded. They call the same service functions; app.js intercepts the forms when it runs.

def _change(action, back):
    try:
        product_id = whole_number(request.form.get("product_id"), 1, INT32_MAX, "The project")
        if action == "remove":
            cart_svc.remove(current_user, product_id)
            flash("Removed from your cart.", "success")
        else:
            cart_svc.set_qty(current_user, product_id, request.form.get("qty", 1), add=(action == "add"))
            flash("Added to your cart." if action == "add" else "Cart updated.", "success")
    except (InputError, cart_svc.CartError) as exc:
        flash(exc.message, "error")
        return redirect(back)
    return redirect(url_for("cart.view"))


@bp.post("/cart/add")
@login_required
def add():
    return _change("add", url_for("shop.catalogue"))


@bp.post("/cart/update")
@login_required
def update():
    return _change("update", url_for("cart.view"))


@bp.post("/cart/remove")
@login_required
def remove():
    return _change("remove", url_for("cart.view"))
