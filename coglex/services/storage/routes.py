"""
this module provides routing rules and endpoints for the database storage service
it handles http requests for crud operations on documents
in collections, with support for query parameters and document keys
"""


# pocketbase storage dict example:
# {
#     "_id": "BVz4AYiqHQYhMLu0MiaSGOivMaX2",
#     **fields
#     "_inserted": "July 20, 2026 at 12:58:17 AM UTC+1",
#     "_patched": "July 20, 2026 at 12:59:49 AM UTC+1",
# }


# importing quart's built-in modules
from quart import Blueprint, request, jsonify, abort

# importing firebase authentication decorator
from coglex import protected

# importing firebase storage helper utils
from coglex.services.storage.utils import _find, _insert, _patch, _delete

# importing base config parameters
import config


# blueprint instance
_storage = Blueprint("_storage", config.APP_IMPORT)


@_storage.route("/storage/<collection>/<key>", methods=["GET"])
@_storage.route("/storage/<collection>/<key>/", methods=["GET"])
@protected()
async def find_one(collection: str, key: str):
    """
    retrieve a single document from a nested collection path based on its key

    args:
        collection (str): slash-delimited nested collection path
        key (str): unique identifier of the document to retrieve
    """
    try:
        # find document matching key
        req = _find(collection, filters=f"id='{key}'")
    except Exception as ex:
        # rethrow exception
        return abort(500, description=str(ex))

    # if no records found, return error
    if not req:
        return abort(404)

    # returning results
    return jsonify(req)


@_storage.route("/storage/<collection>", methods=["GET"])
@_storage.route("/storage/<collection>/", methods=["GET"])
@protected()
async def find_many(collection: str):
    """
    retrieve multiple documents from a nested collection path based on query parameters

    args:
        collection (str): slash-delimited nested collection path
    """
    # safely parse filters from request body
    filters = (await request.get_json() or {}).get("filters")

    try:
        # find documents matching query
        req = _find(collection, filters=filters)
    except Exception as ex:
        # rethrow exception
        return abort(500, description=str(ex))

    # if no records found, return error
    if not req:
        return abort(404)

    # returning results
    return jsonify(req)


@_storage.route("/storage/<collection>", methods=["POST"])
@_storage.route("/storage/<collection>/", methods=["POST"])
@protected()
async def insert_many(collection: str):
    """
    insert multiple documents into a nested collection path

    args:
        collection (str): slash-delimited nested collection path
    """
    # get documents from request body
    documents = (await request.get_json() or {}).get("documents", [])

    # checking required payload
    if not documents:
        return abort(400)

    try:
        # insert documents
        req = _insert(collection, documents)
    except Exception as ex:
        # rethrow exception
        return abort(500, description=str(ex))

    # if record inserted, return success
    return jsonify(req)


@_storage.route("/storage/<collection>/<key>", methods=["PATCH"])
@_storage.route("/storage/<collection>/<key>/", methods=["PATCH"])
@protected()
async def patch_one(collection: str, key: str):
    """
    update a single document in a nested collection path based on its key

    args:
        collection (str): slash-delimited nested collection path
        key (str): unique identifier of the document to update
    """
    # get document from request body
    document = (await request.get_json() or {}).get("document", {})

    # checking required parameters
    if not document:
        return abort(400)

    try:
        # patch document
        req = _patch(collection, index=key, document=document)
    except Exception as ex:
        # rethrow exception
        return abort(500, description=str(ex))

    # if no records found, return error
    if not req:
        return abort(404)

    # if record patched, return success
    return jsonify(req), 200


@_storage.route("/storage/<collection>/<key>", methods=["DELETE"])
@_storage.route("/storage/<collection>/<key>/", methods=["DELETE"])
@protected()
async def delete_one(collection: str, key: str):
    """
    delete a single document from a nested collection path based on its key

    args:
        collection (str): slash-delimited nested collection path
        key (str): unique identifier of the document to delete
    """
    try:
        # delete document
        req = _delete(collection, index=key)
    except Exception as ex:
        # rethrow exception
        return abort(500, description=str(ex))

    # if no records found, return error
    if not req:
        abort(404)

    # if record deleted, return success
    return jsonify(req)
