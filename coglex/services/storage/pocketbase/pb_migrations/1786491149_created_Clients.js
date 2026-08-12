/// <reference path="../pb_data/types.d.ts" />
migrate((app) => {
  const collection = new Collection({
    "createRule": null,
    "deleteRule": null,
    "fields": [
      {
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
      },
      {
        "hidden": false,
        "id": "autodate1127220043",
        "name": "_inserted",
        "onCreate": true,
        "onUpdate": false,
        "presentable": false,
        "system": false,
        "type": "autodate"
      },
      {
        "hidden": false,
        "id": "autodate4155804686",
        "name": "_patched",
        "onCreate": true,
        "onUpdate": true,
        "presentable": false,
        "system": false,
        "type": "autodate"
      }
    ],
    "id": "pbc_1579575298",
    "indexes": [],
    "listRule": null,
    "name": "Clients",
    "system": false,
    "type": "base",
    "updateRule": null,
    "viewRule": null
  });

  return app.save(collection);
}, (app) => {
  const collection = app.findCollectionByNameOrId("pbc_1579575298");

  return app.delete(collection);
})
