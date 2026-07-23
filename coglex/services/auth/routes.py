"""
this module implements rest api endpoints for user authentication and account management
it provides core functionality for logging in, logging out, and retrieving the authenticated user's profile information
"""


# firebase authentication dict example:
# {
#     'iss': 'https://session.firebase.google.com/triolingo-2cdd2',
#     'name': 'Imad Elakhal',
#     'picture': 'https://lh3.googleusercontent.com/a/ACg8ocLzwAeT2FnG4XQUvb2NaNkFq_YdD6oRTRYNgHEC2B1uPcTHyid4=s96-c',
#     'aud': 'triolingo-2cdd2',
#     'auth_time': 1784506277,
#     'user_id': 'BVz4AYiqHQYhMLu0MiaSGOivMaX2',
#     'sub': 'BVz4AYiqHQYhMLu0MiaSGOivMaX2',
#     'iat': 1784506278,
#     'exp': 1785197478,
#     'email': 'elakhal.inc.50@gmail.com',
#     'email_verified': True,
#     'firebase': {
#         'identities': {
#             'google.com': ['114019444410616727319'],
#             'email': ['elakhal.inc.50@gmail.com']
#         },
#         'sign_in_provider': 'google.com'
#     },
#     'uid': 'BVz4AYiqHQYhMLu0MiaSGOivMaX2'
# }


# importing quart's built-in modules
from quart import Blueprint, jsonify, abort, g

# importing firebase admin sdk authentication validation
from firebase_admin import auth

# importing firebase authentication decorator
from coglex import authenticated

# importing base config parameters
import config


# blueprint instance
_auth = Blueprint("_auth", config.APP_IMPORT)


# creating browser session cookie for authenticated user page visits
@_auth.route("/auth/signin/<token>", methods=["GET"])
@_auth.route("/auth/signin/<token>/", methods=["GET"])
async def signin(token: str):
    """
    handles user sign-in by creating a session cookie from an id token
    """
    try:
        # verify the id token with firebase admin sdk
        authentication = auth.verify_id_token(token)
    except Exception:
        # if token is invalid or expired, return 401 Unauthorized
        return abort(401)

    try:
        # create a session cookie with a expiration
        cookie = auth.create_session_cookie(token, expires_in=config.SERVER_SESSION_LIFETIME)
    except Exception:
        return abort(500)

    # create a response with the authentication data
    response = jsonify({
        "authentication": authentication
    })

    # secure session cookie
    response.set_cookie(
        "Authorization",
        cookie,
        max_age=config.SERVER_SESSION_LIFETIME.total_seconds(),
        httponly=True,  # prevents JS theft
        secure=True,    # HTTPS only in production
        samesite="Lax"  # protects against CSRF
    )

    # return response to client
    return response


# route to retrieve the authenticated user's profile information
@_auth.route("/auth/me", methods=["GET"])
@_auth.route("/auth/me/", methods=["GET"])
@authenticated()
async def me():
    """
    retrieves the authenticated user's profile information
    """
    # return user profile data with authentication data
    return jsonify({
        "authentication": g.authentication
    })


# route to log out the user and clear the session cookie
@_auth.route("/auth/leave", methods=["GET"])
@_auth.route("/auth/leave/", methods=["GET"])
async def leave():
    """
    logs out the user and clears the session cookie
    """
    # create a response with a success message
    response = jsonify({"authentication": None})

    # delete the session cookie by name
    response.delete_cookie("Authorization")

    # return response to client
    return response
