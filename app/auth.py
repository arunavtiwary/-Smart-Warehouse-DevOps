import secrets
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
from .extensions import db, limiter
from .models import Organization, User
from .services import InventoryService

auth = Blueprint("auth", __name__)

VALID_ROLES = {"admin", "staff", "viewer"}


@auth.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username", "").strip()).first()
        if user and user.check_password(request.form.get("password", "")):
            login_user(user)
            return redirect(url_for("main.dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@auth.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        org_name = (request.form.get("organization_name") or "").strip()
        role = (request.form.get("role") or "admin").strip().lower()

        if not username or len(password) < 6 or not org_name:
            flash("Username, organization name, and a password (6+ chars) are required.", "error")
            return render_template("register.html")

        if role not in VALID_ROLES:
            role = "admin"

        if User.query.filter_by(username=username).first():
            flash("Username is already taken.", "error")
            return render_template("register.html")

        if Organization.query.filter_by(name=org_name).first():
            flash("Organization already exists. Ask your organization admin to create your user.", "error")
            return render_template("register.html")

        org = Organization(name=org_name)
        db.session.add(org)
        db.session.flush()

        user = User(
            username=username,
            email=email,
            role=role,
            organization_id=org.id,
            api_token=secrets.token_hex(24),
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        InventoryService.log_audit(
            action="USER_REGISTERED",
            entity_type="User",
            entity_id=user.id,
            details=f"Registered organization '{org.name}' with role '{role}'",
            user=user,
            organization_id=org.id,
        )
        db.session.commit()

        login_user(user)
        flash(f"Welcome {user.username}! Workspace '{org.name}' created.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("register.html")


@auth.route("/logout")
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
