/// <reference path="../pb_data/types.d.ts" />
migrate((app) => {
  const collection = app.findCollectionByNameOrId("pbc_521998876")

  // update collection data
  unmarshal({
    "indexes": [
      "CREATE INDEX `idx_7xrge9v8ng` ON `Stages` (`position`)"
    ]
  }, collection)

  return app.save(collection)
}, (app) => {
  const collection = app.findCollectionByNameOrId("pbc_521998876")

  // update collection data
  unmarshal({
    "indexes": []
  }, collection)

  return app.save(collection)
})
