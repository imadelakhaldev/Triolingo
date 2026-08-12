"""
generic utility module providing common helper functions used across the application
contains functions for colored console output, string formatting, concurrent execution, and pocketbase storage database
"""


# type hints
from typing import Any, Dict

# pocketbase storage database
# pip install pocketbase
from pocketbase import PocketBase

# constant config imports
import config


def _auth(username: str = config.POCKETBASE_USERNAME, password: str = config.POCKETBASE_PASSWORD) -> Any:
    """
    authenticate with the storage api using username and password credentials.
    """
    # initialize client with base url
    c = PocketBase(config.POCKETBASE_HOST)

    # generate and return authentication token
    return c.admins.auth_with_password(username, password).token


def _find(collection: str, filters: str = None, token: str = None, size: int = 256, fields: str = None) -> list[Dict] | Dict | None:
    """
    find documents in a collection that match optional filter criteria, handling thousands of records efficiently.
    pass `fields` as a comma-separated string (e.g. "id,name") to only fetch specific columns and reduce payload.
    """
    # fetch a fresh token if none is provided
    # if token is None:
    #     token = _auth()

    # initialize client with base url
    c = PocketBase(config.POCKETBASE_HOST)

    # set authentication token
    if token:
        c.auth_store.save(token)

    # construct query parameters, automatically filtering None values
    params = {k: v for k, v in {"filter": filters, "fields": fields}.items() if v is not None}

    # paginate through results starting from page 1
    index = 1

    # list for storing records
    records = []

    while True:
        # get the list of documents
        response = c.collection(collection).get_list(page=index, per_page=size, query_params=params)

        # extend the list of records
        for item in response.items:
            # convert record to dictionary
            record = dict(vars(item))

            # replace key "id" to be "_id"
            if "id" in record:
                record["_id"] = record.pop("id")

            # add record to list
            records.append(record)

        # break if no more documents are available
        if index >= response.total_pages or len(response.items) == 0:
            break

        # increment the index
        index += 1

    # return empty if no records were found
    if len(records) == 0:
        return None

    # return single record if only one is found
    if len(records) == 1:
        return records[0]

    # return list of records
    return records


def _insert(collection: str, documents: list[dict], token: str = None) -> list[dict]:
    """
    insert multiple documents into a collection in the storage database.
    """
    # fetch a fresh token if none is provided
    # if token is None:
    #     token = _auth()

    # initialize client with base url
    c = PocketBase(config.POCKETBASE_HOST)

    # set authentication token
    if token:
        c.auth_store.save(token)

    # initialize list for storing indexes
    indexes = []

    # create documents and return as dict
    for document in documents:
        # replace key "_id" to be "id"
        if "_id" in document:
            document["id"] = document.pop("_id")

        # append created document
        indexes.append(dict(vars(c.collection(collection).create(document))))

    # return indexes
    return indexes


def _patch(collection: str, index: str, document: dict, token: str = None) -> dict:
    """
    patch a document in a collection in the storage database.
    """
    # fetch a fresh token if none is provided
    # if token is None:
    #     token = _auth()

    # initialize client with base url
    c = PocketBase(config.POCKETBASE_HOST)

    # set authentication token
    if token:
        c.auth_store.save(token)

    # patch document and return as dict
    return dict(vars(c.collection(collection).update(index, document)))


def _delete(collection: str, index: str, token: str = None) -> dict:
    """
    delete a document from a collection in the storage database.
    """
    # fetch a fresh token if none is provided
    # if token is None:
    #     token = _auth()

    # initialize client with base url
    c = PocketBase(config.POCKETBASE_HOST)

    # set authentication token
    if token:
        c.auth_store.save(token)

    # delete document and return as dict
    return dict(vars(c.collection(collection).delete(index)))
