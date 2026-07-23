"""
this module handles the core initialization of the coglex framework, including:
- quart application setup and configuration
- database connection and initialization
- authentication decorators setup
- service module registration
"""


# standard imports
import os
from datetime import datetime, timedelta, timezone

# python's built-in function wrappers
from functools import wraps

# pip install quart
# async-native micro server routing, services, templating, and http serving toolkit
from quart import Quart, request, websocket, g, abort, has_request_context, session

# pip install firebase-admin
# firebase admin sdk for server-side authentication and database management
import firebase_admin
from firebase_admin import credentials, auth

# pip install stripe
# online payment processing provider
import stripe

# importing global utility helper functions
from utils import translate

# importing base config parameters
import config


# server application / coglex container
application = Quart(config.APP_IMPORT, template_folder=config.APP_TEMPLATES, static_folder=config.APP_STATIC)

# application's extra config
application.config.from_mapping({
    # flask config variables
    "SECRET_KEY": config.SERVER_SECRET,
    "PERMANENT_SESSION_LIFETIME": config.SERVER_SESSION_LIFETIME,
    "UPLOAD_FOLDER": config.APP_UPLOAD,
    "MAX_CONTENT_LENGTH": config.MAX_CONTENT_LENGTH,
    "SEND_FILE_MAX_AGE_DEFAULT": config.SEND_FILE_MAX_AGE,

    # babel i18n settings
    # "BABEL_DEFAULT_LOCALE": config.BABEL_DEFAULT,
    # "BABEL_DEFAULT_TIMEZONE": config.BABEL_TIMEZONE,
    # "BABEL_TRANSLATION_DIRECTORIES": config.APP_TRANSLATIONS
})

# check and create upload folder if it doesn't exist
if not os.path.exists(config.APP_UPLOAD):
    os.makedirs(config.APP_UPLOAD)

# initialize firebase admin sdk with service account credentials
firebase_admin.initialize_app(credentials.Certificate(config.FIREBASE_SERVICE))

# setting up stripe payment api key
stripe.api_key = config.STRIPE_KEY


# server key requirement decorator for routes
# mainly used for server-communication api endpoints
def protected(secret: str = config.SERVER_SECRET):
    """
    decorator that protects routes by requiring a valid server key in request headers

    args:
        secret (str): the expected secret key to validate against

    returns:
        decorator: a wrapped function that checks for valid server key before executing the handler
    """
    def decorator(function):
        @wraps(function)
        async def wrapper(*args, **kwargs):
            # dynamically determine if this is an http request or a websocket connection
            # this is due to our project supporting both http and websocket routes
            context = request if has_request_context() else websocket

            # if key does not exist in request / websocket headers or is invalid
            if context.headers.get("X-API-Key") != secret:
                # return 401 unauthorized error
                abort(401)

            # if key is valid, proceed to execute the route handler
            return await function(*args, **kwargs)

        # return wrapper
        return wrapper

    # return decorator
    return decorator


# user authentication requirement decorator for routes
# mainly used for user-facing api endpoints that require user authentication
def authenticated(lifetime: timedelta = config.SERVER_SESSION_LIFETIME):
    """
    decorator that protects routes by requiring valid authentication
    requires user to be logged in with valid session data and credentials
    validates user authentication state before allowing access to protected routes

    args:
        lifetime (timedelta): the maximum allowed age of the authentication token (default: config.SERVER_SESSION_LIFETIME)

    returns:
        decorator: a wrapped function that validates user authentication
    """
    def decorator(f):
        @wraps(f)
        async def wrapper(*args, **kwargs):
            # dynamically determine if this is an http request or a websocket connection
            # this is due to our project supporting both http and websocket routes
            context = request if has_request_context() else websocket

            # variable to hold decoded authentication data after verification
            decoded = None

            # 1. bearer token auth (api fallback)
            # check for bearer token in request / websocket headers
            token = context.headers.get("Authorization", "").replace("Bearer ", "")

            # if token exists
            if token:
                try:
                    # verify it using firebase admin sdk
                    decoded = auth.verify_id_token(token)
                except Exception:
                    # if token is invalid or expired, return 401 Unauthorized
                    abort(401)

            # 2. cookie auth (primary for page visits)
            # if no valid authentication is found already
            if not decoded:
                # check for session cookie in request / websocket cookies
                cookie = context.cookies.get("Authorization")

                # if cookie exists
                if cookie:
                    try:
                        # verify the session cookie with firebase admin sdk
                        decoded = auth.verify_session_cookie(cookie, check_revoked=True)

                    # if cookie is invalid or expired, clear cookie and return 401 Unauthorized
                    except Exception:
                        abort(401)

            # if no valid authentication is found, return 401 Unauthorized
            if not decoded:
                abort(401)

            # check token age if time limit is set (greater than 0)
            if lifetime and lifetime.total_seconds() > 0:
                if decoded.get("iat"):
                    # if token is older than the specified time limit, clear cookie and return 401 Unauthorized
                    if datetime.now(timezone.utc) - datetime.fromtimestamp(decoded.get("iat", 0), tz=timezone.utc) > lifetime:
                        abort(401)

            # if authentication is fully validated, store the decoded authentication data in the request context
            g.authentication = decoded

            # if authentication is valid, proceed to execute the route handler
            return await f(*args, **kwargs)

        # return wrapper
        return wrapper

    # return decorator
    return decorator


# custom 401 unauthorized handler to clear the authentication cookie when raised
@application.errorhandler(401)
def unauthorized(err: Exception):
    """
    error handler for 401 Unauthorized errors, clears authentication cookie and returns 401 Unauthorized response
    """
    # copy the error response so the original exception is not modified
    response = err.get_response()

    # delete the authentication cookie
    response.delete_cookie("Authorization")

    # return response to client
    return response


# locale selection function for flask babel
def localize(authentication: dict = None) -> str:
    """
    locale selector called by Flask-Babel on every request, following the priority order of:
    1. client['native'] — logged-in user's saved preference
    3. Accept-Language header     — browser / OS preference (best match)
    4. config default             — hard fallback ('en')
    """
    # 1. prefer the authenticated user's stored locale
    # if user data exists and locale is set in it
    if authentication and authentication.get("native"):
        # get locale from user data
        locale = authentication.get("native")

        # if locale is valid, return it
        if locale in config.BABEL_LOCALES:
            return locale

    # 3. fall back and return the best match from the browser's Accept-Language header
    return request.accept_languages.best_match(config.BABEL_LOCALES, default=config.BABEL_DEFAULT)


# inject i18n helpers into every Jinja2 template
# {{ _('string', localize()) }}, translate a string
application.jinja_env.globals["_"] = translate

# {{ gettext('string', "fr") }}, same, explicit name
application.jinja_env.globals["gettext"] = translate

# {{ localize() }}, returns the active locale code ex: 'fr-FR'
application.jinja_env.globals["localize"] = localize

# inject config into templates
application.jinja_env.globals["config"] = config


# importing service blueprints
from coglex.services.auth.routes import _auth
from coglex.services.storage.routes import _storage


# importing gateway blueprints
from coglex.gateway.stream.routes import _stream
from coglex.gateway.platform.routes import _platform


# register service blueprints with application
application.register_blueprint(_auth)
application.register_blueprint(_storage)
application.register_blueprint(_stream)
application.register_blueprint(_platform)
