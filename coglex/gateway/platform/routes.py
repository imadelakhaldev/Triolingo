"""
this module serves as the main web interface for the platform, 
users can register, login, access their dashboard, 
learn languages, and manage their profile and transactions
"""


# example firebase client dict
# {
#     "_id": "BVz4AYiqHQYhMLu0MiaSGOivMaX2",
#     "name": "Imad Elakhal",
#     "picture": "https://lh3.googleusercontent.com/a/ACg8ocLzwAeT2FnG4XQUvb2NaNkFq_YdD6oRTRYNgHEC2B1uPcTHyid4=s96-c",
#     "email": "imadelakhaldev@gmail.com",
#     "origin": "MAR",
#     "interests": ["Technology", "Science", "History"],
#     "native": "ar-MA",
#     "target": "en-US"
# }

# example firebase level / stage dict
# {
#     "label": "A1",
#     "caption": "the Tourist Phase",
#     "brief": "Lorem Ipsum is simply dummy text of the printing and typesetting industry.",
#     "count": 12,
#     "position": 2
# }

# example firebase unit dict
# {
#     "stage": "Intro",
#     "label": "Unit_1",
#     "caption": "the Parrot Phase",
#     "brief": "Lorem Ipsum is simply dummy text of the printing and typesetting industry.",
#     "count": 12,
#     "position": 2
# }

# example firebase lesson / class dict
# {
#     "stage": "Intro",
#     "unit": "Unit_1",
#     "label": "Hello & Goodbye",
#     "caption": "Your First Words",
#     "brief": "Lorem Ipsum is simply dummy text of the printing and typesetting industry.",
#     "time": 12,
#     "emoji": "👋",
#     "position": 2
# }

# example firebase transaction dict
# {
#     "client": "BVz4AYiqHQYhMLu0MiaSGOivMaX2",
#     "cost": 100
# }

# example firebase session dict
# {
#     "client": "BVz4AYiqHQYhMLu0MiaSGOivMaX2",
#     "language": "en-US",
#     "stage": "A1",
#     "unit": "Unit_1",
#     "class": "Class_1",
#     "experience": 128,
#     "completion": 83
# }


# standard imports
import time

# pip install requests
import requests

# importing quart's built-in modules
from quart import Blueprint, request, render_template, abort, g, redirect, url_for

# importing firebase admin sdk authentication validation
from firebase_admin import auth

# importing stripe payments
import stripe

# importing firebase authentication helper utils
from coglex import authenticated

# importing firebase storage helper utils
from coglex.services.storage.utils import _insert, _find, _patch

# importing babel internationalization
from utils import translate as _

# importing base config parameters
import config


# blueprint instance
_platform = Blueprint("_platform", config.APP_IMPORT)


# initial route
@_platform.route("/", methods=["GET"])
async def init():
    """
    initial route redirecting to platform if user is already authenticated
    """
    # if user is logged in, redirect to platform
    if request.cookies.get("Authorization"):
        # redirect to main page
        return redirect(url_for("_platform.platform"))

    # redirect to registration page
    return redirect(url_for("_platform.registration"))


# initial welcome route
@_platform.route("/registration", methods=["GET"])
@_platform.route("/registration/", methods=["GET"])
@_platform.route("/registration/<token>", methods=["GET"])
@_platform.route("/registration/<token>/", methods=["GET"])
async def registration(token: str = None):
    """
    initial user registration route
    """
    # if user is logged in, redirect to platform
    if request.cookies.get("Authorization"):
        # redirect to main page
        return redirect(url_for("_platform.platform"))

    # retreiving client ip address for country / origin determination
    remote, country = request.headers.get("X-Forwarded-For", request.remote_addr), None

    # making a request to geojs api for country retrieval given client ip
    try:
        r = requests.get(f"https://get.geojs.io/v1/ip/country/{remote}.json", timeout=3)

        # geojs returns alpha-3 iso code
        country = r.json().get("country_3") or None
    except Exception:
        # continue if request fails
        pass

    # request is authenticating after acquiring Google token
    if token:
        try:
            # verify the id token with firebase admin sdk
            authentication = auth.verify_id_token(token)
        except Exception:
            # if token is invalid or expired, return 401 Unauthorized
            return abort(401)

        # check if user document already exists in database
        customer = _find("Clients", filters=f"id = '{authentication['uid']}'")

        # if no user document exists
        if not customer:
            # create one
            _insert("Clients", [{
                "_id": authentication["uid"],

                # profile information
                "name": authentication.get("name"),
                "picture": authentication.get("picture"),
                "email": authentication.get("email"),
                "origin": country,

                # global settings
                "native": request.accept_languages.best_match(config.BABEL_LOCALES, default=config.BABEL_DEFAULT),
                "target": config.BABEL_DEFAULT,
            }])

            # insert free initial balance
            _insert("Transactions", [{
                "client": authentication["uid"],
                "cost": 258000
            }])

        try:
            # create a session cookie with a expiration
            cookie = auth.create_session_cookie(token, expires_in=config.SERVER_SESSION_LIFETIME)
        except Exception:
            return abort(500)

        # create a response redirecting to main page if no level is provided the route selects first on database
        response = redirect(url_for("_platform.platform"))

        # secure session cookie
        response.set_cookie(
            "Authorization",
            cookie,
            max_age=config.SERVER_SESSION_LIFETIME.total_seconds(),
            httponly=False,  # prevents JS theft
            secure=False,    # HTTPS only in production
            samesite="Lax"  # protects against CSRF
        )

        # return response to client
        return response

    # render the html template
    return await render_template("registration.html")


@_platform.route("/platform", methods=["GET"])
@_platform.route("/platform/", methods=["GET"])
@authenticated()
async def platform():
    """
    main platform dashboard route
    """
    # retrieving user's document from database
    authentication = _find("Clients", filters=f"id = '{g.authentication['uid']}'")

    # user passed the authentication decorator, but has no account, return unauthorized
    if not authentication:
        return abort(401)

    # retrieve static curriculum stages
    try:
        stages = _find("Stages")
    except Exception:
        # abort if database request fails, no stages to display
        return abort(500)

    # if stages is a dict, turn into a list
    if isinstance(stages, dict):
        stages = [stages]

    # reorder stages by position, stages might be None (TypeError: 'NoneType' object is not iterable)
    stages = sorted(stages, key=lambda stage: stage.get("position", 0))

    # list holding transaction and session documents
    transactions, sessions = [], []

    try:
        # retreiving user's transactions from database, if any
        transactions = _find("Transactions", filters=f"client = '{authentication.get('_id')}'")

        # transactions might be a single dict or a list of dicts, ensure it's always a list
        if isinstance(transactions, dict):
            transactions = [transactions]
    except Exception:
        # continue
        pass

    try:
        # retreiving user's sessions from database, if any
        sessions = _find("Sessions", filters=f"client = '{authentication.get('_id')}' && language = '{authentication.get('target')}'")

        # sessions might be a single dict or a list of dicts, ensure it's always a list
        if isinstance(sessions, dict):
            sessions = [sessions]
    except Exception:
        # continue
        pass

    # order sessions by "_insert" date ascending
    if sessions:
        sessions.sort(key=lambda session: session.get("_inserted"), reverse=False)

    # render the html template
    return await render_template("platform.html", authentication=authentication, stages=stages, transactions=transactions, sessions=sessions or [])


@_platform.route("/platform/<level>", methods=["GET"])
@_platform.route("/platform/<level>/", methods=["GET"])
@authenticated()
async def curriculum(level: str):
    """
    user curriculum route
    """
    # retrieving user's document from database
    authentication = _find("Clients", filters=f"id = '{g.authentication['uid']}'")

    # user passed the authentication decorator, but has no account, return unauthorized
    if not authentication:
        return abort(401)

    # retrieve current stage
    try:
        stage = _find("Stages", filters=f"id = '{level}'")
    except Exception:
        # abort if database request fails, no stages to display
        return abort(404)

    # retreive previous and next stage from database
    previous, next = None, None

    # if previous stage exists
    try:
        if stage.get("position", 0) > 1:
            previous = _find("Stages", filters=f"position = {stage.get('position', 0) - 1}")
    except Exception:
        # continue
        pass

    # if next stage exists
    try:
        next = _find("Stages", filters=f"position = {stage.get('position', 0) + 1}")
    except Exception:
        # continue
        pass

    # retrieve static curriculum units
    try:
        units = _find("Units", filters=f"stage = '{level}'")
    except Exception:
        # abort if database request fails, no stages to display
        return abort(404)

    # if units is a dict, turn into a list
    if isinstance(units, dict):
        units = [units]

    # sort units by position
    units = sorted(units, key=lambda unit: unit.get("position", 0))

    # list holding transaction and session documents
    transactions, sessions = [], []

    try:
        # retreiving user's transactions from database, if any
        transactions = _find("Transactions", filters=f"client = '{authentication.get('_id')}'")

        # transactions might be a single dict or a list of dicts, ensure it's always a list
        if isinstance(transactions, dict):
            transactions = [transactions]
    except Exception:
        # continue
        pass

    try:
        # retreiving user's sessions from database, if any
        sessions = _find("Sessions", filters=f"client = '{authentication.get('_id')}' && language = '{authentication.get('target')}'")

        # sessions might be a single dict or a list of dicts, ensure it's always a list
        if isinstance(sessions, dict):
            sessions = [sessions]
    except Exception:
        # continue
        pass

    # order sessions by "_insert" date ascending
    if sessions:
        sessions.sort(key=lambda session: session.get("_inserted"), reverse=False)

    # render the html template
    return await render_template("curriculum.html", authentication=authentication, stage=stage, previous=previous, next=next, units=units, transactions=transactions, sessions=sessions or [])


@_platform.route("/platform/<level>/<unit>", methods=["GET"])
@_platform.route("/platform/<level>/<unit>/", methods=["GET"])
@authenticated()
async def syllabus(level: str, unit: str):
    """
    user syllabus route
    """
    # retrieving user's document from database
    authentication = _find("Clients", filters=f"id = '{g.authentication['uid']}'")

    # user passed the authentication decorator, but has no account, return unauthorized
    if not authentication:
        return abort(401)

    # retrieve current stage
    try:
        stage = _find("Stages", filters=f"id = '{level}'")
    except Exception:
        # abort if database request fails, no stages to display
        return abort(404)

    # retrieve current unit
    try:
        unit = _find("Units", filters=f"id = '{unit}'")
    except Exception:
        # abort if database request fails, no unit to display
        return abort(404)

    # retreive previous and next unit from database
    previous, next = None, None

    # if previous unit exists
    try:
        if unit.get("position", 0) > 1:
            previous = _find("Units", filters=f"position = {unit.get('position', 0) - 1}")
    except Exception:
        # continue
        pass

    # if next unit exists
    try:
        next = _find("Units", filters=f"position = {unit.get('position', 0) + 1}")
    except Exception:
        # continue
        pass

    # retrieve static curriculum classes / lesson
    try:
        classes = _find("Classes", filters=f"unit = '{unit['_id']}'")
    except Exception:
        # abort if database request fails, no classes to display
        return abort(404)

    # if classes is a dict, turn into a list
    if isinstance(classes, dict):
        classes = [classes]

    # sort classes by position
    classes = sorted(classes, key=lambda _class: _class.get("position", 0))

    # list holding transaction and session documents
    transactions, sessions = [], []

    try:
        # retreiving user's transactions from database, if any
        transactions = _find("Transactions", filters=f"client = '{authentication.get('_id')}'")

        # transactions might be a single dict or a list of dicts, ensure it's always a list
        if isinstance(transactions, dict):
            transactions = [transactions]
    except Exception:
        # continue
        pass

    try:
        # retreiving user's sessions from database, if any
        sessions = _find("Sessions", filters=f"client = '{authentication.get('_id')}' && language = '{authentication.get('target')}'")

        # sessions might be a single dict or a list of dicts, ensure it's always a list
        if isinstance(sessions, dict):
            sessions = [sessions]
    except Exception:
        # continue
        pass

    # order sessions by "_insert" date ascending
    if sessions:
        sessions.sort(key=lambda session: session.get("_inserted"), reverse=False)

    # render the html template
    return await render_template("syllabus.html", authentication=authentication, stage=stage, unit=unit, previous=previous, next=next, classes=classes, transactions=transactions, sessions=sessions or [])


@_platform.route("/platform/<level>/<unit>/<lesson>", methods=["GET"])
@_platform.route("/platform/<level>/<unit>/<lesson>/", methods=["GET"])
@authenticated()
async def ongoing(level: str, unit: str, lesson: str):
    """
    user's ongoing lesson route
    """
    # retrieving user's document from database
    authentication = _find("Clients", filters=f"id = '{g.authentication['uid']}'")

    # user passed the authentication decorator, but has no account, return unauthorized
    if not authentication:
        return abort(401)

    # retrieve current stage
    try:
        stage = _find("Stages", filters=f"id = '{level}'")

        # if stage doesn't exist, return 404
        if not stage:
            return abort(404)
    except Exception:
        # abort if database request fails, no stage to display
        return abort(500)

    # retrieve current unit
    try:
        unit = _find("Units", filters=f"id = '{unit}'")

        # if unit doesn't exist, return 404
        if not unit:
            return abort(404)
    except Exception:
        # abort if database request fails, no unit to display
        return abort(500)

    # retrieve current class
    try:
        _class = _find("Classes", filters=f"id = '{lesson}'")

        # if class doesn't exist, return 404
        if not _class:
            return abort(404)
    except Exception:
        # abort if database request fails, no class to display
        return abort(500)

    # retreive all transactions
    try:
        transactions = _find("Transactions", filters=f"client = '{authentication.get('_id')}'")

        # transactions might be a single dict or a list of dicts, ensure it's always a list
        if isinstance(transactions, dict):
            transactions = [transactions]
    except Exception:
        # continue
        pass

    # lesson requires a certain number of transactions to unlock
    if sum(transaction.get("cost", 0) for transaction in transactions) < _class.get("time", 0) * 51500:
        # should redirect to stripe payment endpoint later
        return redirect(url_for("_platform.syllabus", level=stage["_id"], unit=unit["_id"]))

    # render the html template
    return await render_template("ongoing.html", authentication=authentication, stage=stage, unit=unit, _class=_class)


@_platform.route("/account", methods=["GET", "POST"])
@_platform.route("/account/", methods=["GET", "POST"])
@authenticated()
async def account():
    """
    user account route
    """
    # retrieving user's document from database
    authentication = _find("Clients", filters=f"id = '{g.authentication['uid']}'")

    # user passed the authentication decorator, but has no account, return unauthorized
    if not authentication:
        return abort(401)

    # request is posting data
    if request.method == "POST":
        # getting the content from the request
        content = await request.get_json() or await request.form

        # checking for the presence of required data
        if not content.get("name") or not content.get("age") or not content.get("origin"):
            # aborting the request
            return abort(400)

        # checking if name is valid, simple string
        try:
            # parsing value
            name = str(content.get("name")).strip()

        # if invalid
        except Exception:
            # aborting the request
            return abort(400)

        # checking if age is valid, integer, between 3 - 116
        try:
            # parsing value
            age = int(content.get("age"))

            # checking if age is within valid range
            if not (3 <= age <= 116):
                # aborting the request
                return abort(400)

        # if invalid
        except Exception:
            # aborting the request
            return abort(400)

        # checking if origin is valid, within available config countries
        if content.get("origin") not in config.AVAILABLE_ORIGINS:
            # aborting the request
            return abort(400)

        # updating the user's account
        _patch("Clients", authentication.get("_id"), {
            "name": name,
            "age": age,
            "origin": content.get("origin")
        })

        # redirecting to main dashboard
        return redirect(url_for("_platform.platform"))

    # retreiving user's sessions
    try:
        # retreiving user's sessions from database, if any
        sessions = _find("Sessions", filters=f"client = '{authentication.get('_id')}' && language = '{authentication.get('target')}'")

        # sessions might be a single dict or a list of dicts, ensure it's always a list
        if isinstance(sessions, dict):
            sessions = [sessions]
    except Exception:
        # continue
        pass

    # render the html template
    return await render_template("account.html", authentication=authentication, sessions=sessions or [])


@_platform.route("/settings", methods=["GET", "POST"])
@_platform.route("/settings/", methods=["GET", "POST"])
@authenticated()
async def settings():
    """
    user settings route
    """
    # retrieving user's document from database
    authentication = _find("Clients", filters=f"id = '{g.authentication['uid']}'")

    # user passed the authentication decorator, but has no account, return unauthorized
    if not authentication:
        return abort(401)

    # request is posting data
    if request.method == "POST":
        # getting the content from the request
        content = await request.get_json() or await request.form

        # checking for the presence of required data
        if not content.get("native") or not content.get("target"):
            # aborting the request
            return abort(400)

        # checking if native is valid, within available languages config
        if content.get("native") not in config.BABEL_LOCALES:
            # aborting the request
            return abort(400)

        # checking if target is valid, within available languages config
        if content.get("target") not in config.BABEL_LOCALES:
            # aborting the request
            return abort(400)

        # interests

        # checking that passed interests are valid, within available interests config
        for interest in content.getlist("interests"):
            if interest not in config.AVAILABLE_INTERESTS:
                # aborting the request
                return abort(400)

        # updating the user's account
        _patch("Clients", authentication.get("_id"), {
            "native": content.get("native"),
            "target": content.get("target"),
            "interests": content.getlist("interests")
        })

        # redirecting to main dashboard
        return redirect(url_for("_platform.platform"))

    # render the html template
    return await render_template("settings.html", authentication=authentication)


@_platform.route("/stripe", methods=["GET"])
@_platform.route("/stripe/", methods=["GET"])
@authenticated()
async def payment():
    """
    stripe payment route
    """
    # retrieving user's document from database
    authentication = _find("Clients", filters=f"id = '{g.authentication['uid']}'")

    # user passed the authentication decorator, but has no account, return unauthorized
    if not authentication:
        return abort(401)

    # retrieving user's locale for checkout customisation
    locale = authentication.get("native").split("-")[0].lower()

    # filtering locale for available stripe languages
    if locale not in ["bg", "cs", "da", "de", "el", "en", "es", "et", "fi", "fil", "fr", "hr", "hu", "id", "it", "ja", "ko", "lt", "lv", "ms", "mt", "nb", "nl", "pl", "pt", "ro", "ru", "sk", "sl", "sv", "th", "tr", "vi", "zh"]:
        # defaulting to auto
        locale = "auto"

    try:
        # creating a new checkout session with the user's information
        _session = stripe.checkout.Session.create(
            customer_email=authentication["email"],  # pre-filling the email field
            client_reference_id=authentication["_id"],  # ties the session back to your user
            metadata={
                "client": authentication["_id"]
            },
            locale=locale,
            line_items=[
                {
                    "quantity": 30,
                    "price_data": {
                        "currency": "usd",
                        "unit_amount": 7,  # in cents
                        # "recurring": {"interval": "month"},  # remove for one-time
                        "product_data": {
                            "name": _("Triolingo Minutes", locale),
                            "description": _("Purchase Triolingo realtime voice language practice minutes.", locale),
                            "unit_label": _("Minutes", locale),
                            "images": [f"{config.BASE_URL}/static/img/app-icon-platform.png"]
                        },
                    },
                    "adjustable_quantity": {
                        "enabled": True,
                        "minimum": 30,
                        "maximum": 43200,
                    },
                }
            ],
            mode="payment",  # or "subscription" for subscription
            success_url=f"{config.BASE_URL}/",
            cancel_url=f"{config.BASE_URL}/",
        )

        # redirecting user to stripe session checkout page
        return redirect(_session.url)
    except Exception:
        # aborting the request on stripe error
        return abort(500)


@_platform.route("/stripe/callback", methods=["POST"])
@_platform.route("/stripe/callback/", methods=["POST"])
async def callback():
    """
    stripe callback route
    """
    try:
        # constructing the event
        event = stripe.Webhook.construct_event(
            await request.get_data(), request.headers.get("Stripe-Signature"), config.STRIPE_SECRET
        )
    except Exception:
        # invalid payload
        return {}, 200

    # checking if the event is a checkout session completed event
    if event["type"] == "checkout.session.completed":
        # getting the session
        session = event["data"]["object"]

        # only process if payment was successful
        if session.payment_status != "paid":
            return {}, 200

        # retreiving client id
        client = session.client_reference_id

        # retreiving minutes purchased
        line_items = stripe.checkout.Session.list_line_items(session.id)
        minutes = line_items.data[0].quantity if line_items.data else 0

        # checking if client id and minutes purchased are valid
        if not client or not minutes:
            return {}, 200

        # updating the user's balance with purchased minutes
        _insert("Transactions", [{
            "client": client,
            "cost": minutes * 51500
        }])

    # returning response
    return {}, 200
