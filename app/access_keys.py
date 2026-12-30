"""AI access page: create and revoke personal keys for the MCP server."""

import hashlib
import secrets

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.auth import login_required
from app.extensions import db
from app.models import AccessKey

access_keys = Blueprint("access_keys", __name__, url_prefix="/access-keys")


def hash_key(raw_key):
    # Keys are long and random, so plain SHA-256 is enough
    return hashlib.sha256(raw_key.encode()).hexdigest()


def create_key(user_id, name, can_write):
    """Save a new key and return it. Only its hash is stored."""
    raw_key = "ss_" + secrets.token_urlsafe(24)
    db.session.add(AccessKey(user_id=user_id, name=name, can_write=can_write, key_hash=hash_key(raw_key)))
    db.session.commit()
    return raw_key


def find_key(raw_key):
    """Return the AccessKey for a key, or None if it is unknown or was revoked."""
    return AccessKey.query.filter_by(key_hash=hash_key(raw_key or "")).first()


@access_keys.route("/", methods=["GET", "POST"])
@login_required
def list_keys():
    new_key = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name or len(name) > 64:
            flash("Please give the key a name (at most 64 characters).", "error")
        else:
            new_key = create_key(session["user_id"], name, request.form.get("access") == "write")

    keys = AccessKey.query.filter_by(user_id=session["user_id"]).order_by(AccessKey.created_at.desc()).all()
    return render_template("access_keys.html", keys=keys, new_key=new_key)


@access_keys.post("/<int:key_id>/revoke")
@login_required
def revoke_key(key_id):
    key = AccessKey.query.filter_by(id=key_id, user_id=session["user_id"]).first_or_404()
    db.session.delete(key)
    db.session.commit()
    flash("Key revoked.", "success")
    return redirect(url_for("access_keys.list_keys"))
