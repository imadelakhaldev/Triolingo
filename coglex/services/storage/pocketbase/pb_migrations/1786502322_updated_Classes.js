/// <reference path="../pb_data/types.d.ts" />
migrate((app) => {
  const collection = app.findCollectionByNameOrId("pbc_1543714995")

  // update collection data
  unmarshal({
    "indexes": [
      "CREATE INDEX `idx_3wa8lvybdn` ON `Classes` (\n  `stage`,\n  `unit`\n)"
    ]
  }, collection)

  return app.save(collection)
}, (app) => {
  const collection = app.findCollectionByNameOrId("pbc_1543714995")

  // update collection data
  unmarshal({
    "indexes": []
  }, collection)

  return app.save(collection)
})
