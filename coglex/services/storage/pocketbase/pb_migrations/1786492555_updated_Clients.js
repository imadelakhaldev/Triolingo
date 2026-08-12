/// <reference path="../pb_data/types.d.ts" />
migrate((app) => {
  const collection = app.findCollectionByNameOrId("pbc_1579575298")

  // update field
  collection.fields.addAt(0, new Field({
    "autogeneratePattern": "[A-Za-z0-9_-]{16}",
    "help": "",
    "hidden": false,
    "id": "text3208210256",
    "max": 64,
    "min": 1,
    "name": "id",
    "pattern": "^[A-Za-z0-9_-]+$",
    "presentable": false,
    "primaryKey": true,
    "required": true,
    "system": true,
    "type": "text"
  }))

  return app.save(collection)
}, (app) => {
  const collection = app.findCollectionByNameOrId("pbc_1579575298")

  // update field
  collection.fields.addAt(0, new Field({
    "autogeneratePattern": "[A-Za-z0-9_-]{16}",
    "help": "",
    "hidden": false,
    "id": "text3208210256",
    "max": 64,
    "min": 16,
    "name": "id",
    "pattern": "^[A-Za-z0-9_-]+$",
    "presentable": false,
    "primaryKey": true,
    "required": true,
    "system": true,
    "type": "text"
  }))

  return app.save(collection)
})
