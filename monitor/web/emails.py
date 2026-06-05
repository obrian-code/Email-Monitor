from flask import Blueprint, render_template, request, session, redirect, url_for
from monitor.auth.decorators import login_required
from monitor.database.repositories import email_repository
from monitor.database.repositories import account_repository

emails = Blueprint("emails", __name__, url_prefix="/emails")


@emails.before_request
def check_login():
    if "user_id" not in session:
        return redirect(url_for("auth.login", next=request.path))


@emails.route("")
def list_emails():
    page = request.args.get("page", 1, type=int)
    per_page = 50
    account_id = request.args.get("account_id", None, type=int)
    category = request.args.get("category", "")
    search = request.args.get("search", "")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    preview_id = request.args.get("preview", None, type=int)

    total = email_repository.count(
        account_id=account_id,
        category=category or None,
        search=search or None,
        date_from=date_from or None,
        date_to=date_to or None,
    )
    total_pages = max(1, (total + per_page - 1) // per_page)
    offset = (page - 1) * per_page

    email_list = email_repository.get_all(
        limit=per_page,
        offset=offset,
        account_id=account_id,
        category=category or None,
        search=search or None,
        date_from=date_from or None,
        date_to=date_to or None,
    )

    accounts = account_repository.get_all()

    preview_email = None
    if preview_id:
        from monitor.database.repositories import email_repository as er
        import json
        preview_email = er.get_by_id(preview_id)

    return render_template(
        "emails.html",
        emails=email_list,
        accounts=accounts,
        page=page,
        total_pages=total_pages,
        total=total,
        per_page=per_page,
        account_id=account_id,
        category=category,
        search=search,
        date_from=date_from,
        date_to=date_to,
        preview_email=preview_email,
    )
