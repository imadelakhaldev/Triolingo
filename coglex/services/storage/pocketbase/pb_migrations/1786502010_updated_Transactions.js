/// <reference path="../pb_data/types.d.ts" />
migrate((app) => {
  const collection = app.findCollectionByNameOrId("pbc_2768340402")

  // update collection data
  unmarshal({
    "indexes": [
      "CREATE INDEX `idx_c4xesd7kt1` ON `Transactions` (`client`)"
    ]
  }, collection)

  return app.save(collection)
}, (app) => {
  const collection = app.findCollectionByNameOrId("pbc_2768340402")

  // update collection data
  unmarshal({
    "indexes": []
  }, collection)

  return app.save(collection)
})
