"""
websocket route module for Gemini live audio proxy

this module exposes the "/stream" websocket endpoint and starts the
asynchronous relay between browser websocket clients and the Gemini
realtime websocket service.
"""


# importing flask's built-in modules
from quart import Blueprint, websocket, abort, g

# importing firebase authentication helper utils
from coglex import authenticated

# importing firebase storage helper utils
from coglex.services.storage.utils import _find

# importing blueprint utilities used in current routing context
from coglex.gateway.stream.utils import relay

# importing base config parameters
import config


# blueprint instance
_stream = Blueprint("_stream", config.APP_IMPORT)


# websocket route for Gemini live audio proxy
@_stream.websocket("/stream/<level>/<unit>/<lesson>/")
@authenticated()
async def bidirectional(level: str, unit: str, lesson: str):
    """
    the websocket route serves as a proxy for the Gemini live audio
    service, relaying audio streams between the browser and Gemini
    """
    # find user document in Customers collection using uid from g.authentication
    authentication = _find("Clients", filters=f"id = '{g.authentication['uid']}'")

    # if not found, user has a valid token but no document profile
    if not authentication:
        abort(404)

    # we must retreive level's data from firebase database
    level = _find("Stages", filters=f"id = '{level}'")

    # validate level retreival
    if not level:
        abort(404)

    # we must retreive unit's data from firebase database
    unit = _find("Units", filters=f"id = '{unit}'")

    # validate unit retreival
    if not unit:
        abort(404)

    # we must retreive lesson's data from firebase database
    lesson = _find("Classes", filters=f"id = '{lesson}'")

    # validate lesson retreival
    if not lesson:
        abort(404)

    # then we verify is the user has enough balance for the lesson to allow starting the relay
    try:
        # retreiving user's transactions from database, if any
        transactions = _find("Transactions", filters=f"client = '{authentication['_id']}'")

        # if no transactions, convert it to empty list
        if not transactions:
            transactions = []

        # if single transaction found, convert it to list
        if isinstance(transactions, dict):
            transactions = [transactions]
    except Exception:
        # if something went wrong, abort the request
        abort(500)

    # if the sum of all transactions (positive and negatives) is less than the required balance, abort the request
    if sum(transaction["cost"] for transaction in transactions) < lesson["time"] * 51500:
        abort(403)

    # dynamically format the system prompt
    system = config.GEMINI_SYSTEM.format(
        # user data
        CLIENT_NAME=authentication.get("name"),
        CLIENT_AGE=authentication.get("age"),
        CLIENT_INTERESTS=authentication.get("interests", []),

        # user profile data
        CLIENT_NATIVE=authentication.get("native"),
        CLIENT_TARGET=authentication.get("target"),

        # USER_FLUENCY=customer.get("fluency", 0),
        # USER_GRAMMAR=customer.get("grammar", 0),
        # USER_VOCABULARY=customer.get("vocabulary", 0),
        # USER_PRONUNCIATION=customer.get("pronunciation", 0),
        # USER_ENGAGEMENT=customer.get("engagement", 0),
        # USER_RELEVANCY=customer.get("relevancy", 0),

        # curriculum level data
        LEVEL_LABEL=level.get("label"),
        LEVEL_CAPTION=level.get("caption"),
        LEVEL_BRIEF=level.get("brief"),
        LEVEL_BEHAVIORAL=level.get("behavioral"),
        LEVEL_TECHNIQUE=level.get("technique"),
        LEVEL_L1_USAGE=level.get("l1_usage"),
        LEVEL_L1_RULE=level.get("l1_rule"),
        LEVEL_L2_USAGE=level.get("l2_usage"),
        LEVEL_L2_RULE=level.get("l2_rule"),

        # curriculum unit data
        UNIT_LABEL=unit.get("label"),
        UNIT_CAPTION=unit.get("caption"),
        UNIT_BRIEF=unit.get("brief"),

        # curriculum lesson data
        LESSON_LABEL=lesson.get("label"),
        LESSON_CAPTION=lesson.get("caption"),
        LESSON_BRIEF=lesson.get("brief")
    )

    # get the websocket client
    client = websocket._get_current_object()

    # start the relay proxy
    await relay(client, system, authentication["_id"], authentication["target"], level["_id"], unit["_id"], lesson["_id"], limit=lesson['time'])


# Gemini Pricing:
# INPUT (TEXT): $0.75 / 1M TOKENS
# INPUT (AUDIO): $3.00 / 1M TOKENS
# INPUT (IMAGE / VIDEO): $1.00 / 1M TOKENS (ignored for this example)

# OUTPUT (TEXT): $4.50 / 1M TOKENS (ignored for this example)
# OUTPUT (AUDIO): $12.00 / 1M TOKENS


# Middle Layer:
# ITU (Internal Token Units) = INPUT_TEXT_TOKENS * 1 + INPUT_AUDIO_TOKENS * 4 + OUTPUT_TEXT_TOKENS * 6 + OUTPUT_AUDIO_TOKENS * 16


# Therefore Cost Breakdown:
# 1 ITU = $0.75 / 1M TOKENS = $0.00000075
# 1,000,000 ITU = $0.75

# 70% Profit Margins:
# 1 ITU = $0.000001275
# 1,000,000 ITU = $1.275


# Timing Estimations (Standard):
# 1 MIN ≈ (7500 * 1) + (5000 * 4) + (1500 * 16) = 51500 ITUs
# 1 MIN ≈ $0.038625 (Cost)
# 1 MIN ≈ $0.0656625 (Sell)

# 10 MIN ≈ 515000 ITUs
# 10 MIN ≈ $0.38625
# 10 MIN ≈ $0.656625

# 15 MIN ≈ 772500 ITUs
# 15 MIN ≈ $0.579375
# 15 MIN ≈ $0.9849375

# 30 MIN ≈ 1545000 ITUs
# 30 MIN ≈ $1.15875
# 30 MIN ≈ $1.969875

# 1 HOUR ≈ 3090000 ITUs
# 1 HOUR ≈ $2.3175
# 1 HOUR ≈ $3.93975

# Timing Estimation (Realistic Conversation) [ might be the new charge per minute ]:
# 1 TURN = 13000 ITUs (Average)
# 1 MIN ≈ 6 TURNS = 78000 ITUs = $0.0585 (Cost)
# 1 MIN ≈ 6 TURNS = 78000 ITUs = $0.09945 (Sell)

# 10 MIN = 780000 ITUs
# 10 MIN = $0.585
# 10 MIN = $0.9945

# 15 MIN = 1170000 ITUs
# 15 MIN = $0.8775
# 15 MIN = $1.49175

# 30 MIN = 2340000 ITUs
# 30 MIN = $1.755
# 30 MIN = $2.9835

# 1 HOUR = 4680000 ITUs
# 1 HOUR = $3.51
# 1 HOUR = $5.967
