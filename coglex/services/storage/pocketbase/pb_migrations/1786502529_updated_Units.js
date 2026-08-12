/// <reference path="../pb_data/types.d.ts" />
migrate((app) => {
  const collection = app.findCollectionByNameOrId("pbc_3812091302")

  // update collection data
  unmarshal({
    "indexes": [
      "CREATE INDEX `idx_od03zrc78y` ON `Units` (`stage`)",
      "CREATE INDEX `idx_uqwea7i1e2` ON `Units` (`position`)"
    ]
  }, collection)

  return app.save(collection)
}, (app) => {
  const collection = app.findCollectionByNameOrId("pbc_3812091302")

  // update collection data
  unmarshal({
    "indexes": [
      "CREATE INDEX `idx_od03zrc78y` ON `Units` (`stage`)"
    ]
  }, collection)

  return app.save(collection)
})
