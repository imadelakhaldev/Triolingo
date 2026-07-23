"""
firestore interpretation utilities for crud operations
this module provides utility functions for creating, reading, updating and deleting
records in firestore collections, it includes functions for finding records,
inserting new records, patching existing records, and deleting records
"""


# standard imports
from typing import Sequence, Union
from datetime import datetime, timezone

# importing firebase admin sdk firestore database
from firebase_admin import firestore


# custom data typing for collection path referencing
CollectionPath = Union[str, Sequence[str]]


def _resolve(collection: CollectionPath):
    """
    resolve a firestore collection reference from a collection path

    the helper accepts either a top-level collection name or a nested path:
      - "Levels"
      - ["Levels", level_id, "Units"]
      - ["Levels", level_id, "Units", unit_id, "Lessons"]

    the path must end on a collection name (odd number of path segments)
    """
    # firebase referencing client
    reference = firestore.client()

    # if path is a direct collection
    if isinstance(collection, str):
        # return a simple collection reference
        return reference.collection(collection)

    # validating passed path length
    if not collection or len(collection) % 2 == 0:
        raise ValueError()

    # constructing full collection reference
    for index, segment in enumerate(collection):
        if index % 2 == 0:
            reference = reference.collection(segment)
        else:
            reference = reference.document(segment)

    # return ready reference
    return reference


# utility helper for finding documents in a collection with optional filters and key
def _find(collection: CollectionPath, key: str = None, filters: list[list] = None):
    # reference to the specified collection in firestore database
    reference = _resolve(collection)

    # if key is provided
    if key:
        # find the document with the specified key in the collection reference
        document = reference.document(key).get()

        # if document doesn't exist, return None, otherwise return the document data with its id
        return {"_id": document.id, **document.to_dict()} if document.exists else None

    # apply filters to the query if provided
    # example filters: [["name", "==", "John"]], [["age", ">=", 18]]
    for _filter in filters or []:
        # each filter is expected to be a list of three elements: [field, operator, value]
        reference = reference.where(_filter[0], _filter[1], _filter[2])

    # execute the query and return the list of documents that match the filters, each document includes its id and data
    documents = [
        {"_id": document.id, **document.to_dict()}
        for document in reference.stream()
    ]

    # if no documents found, return None
    if not documents:
        return None

    # otherwise return the list of documents (or single document if only one found)
    return documents[0] if len(documents) == 1 else documents


def _insert(collection: CollectionPath, documents: list[dict]):
    # list to hold reference ids of inserted documents
    references = []

    # for each document to be inserted
    for document in documents:
        # add an "_inserted" timestamp field
        document["_inserted"] = datetime.now(timezone.utc)

        # create a new document reference with an auto-generated id in the specified collection
        reference = _resolve(collection).document(document.pop("_id") if "_id" in document else None)

        # set the document data to the provided document
        reference.set(document)

        # add the reference id of the inserted document to the list of references
        references.append(reference.id)

    # return the reference id of the inserted document if only one document was inserted, otherwise return the list of reference ids
    return references[0] if len(references) == 1 else references


def _patch(collection: CollectionPath, key: str, document: dict):
    # reference to the document with the specified key in the specified collection in firestore database
    reference = _resolve(collection).document(key)

    # if the document with the specified key doesn't exist, return None
    if not reference.get().exists:
        return None

    # add a "_patched" timestamp field to the document data
    document["_patched"] = datetime.now(timezone.utc)

    # update the document with the provided data, this will only update the fields provided in the document and leave other fields unchanged
    reference.update(document)

    # return the reference id of the patched document to indicate success
    return key


def _delete(collection: CollectionPath, key: str):
    # reference to the document with the specified key in the specified collection in firestore database
    reference = _resolve(collection).document(key)

    # if the document with the specified key doesn't exist, return None
    if not reference.get().exists:
        return None

    # delete the document
    reference.delete()

    # return the reference id of the deleted document to indicate success
    return key
