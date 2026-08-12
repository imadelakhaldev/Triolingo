/// <reference path="../pb_data/types.d.ts" />
migrate((app) => {
  const collection = app.findCollectionByNameOrId("pbc_593012572")

  // update collection data
  unmarshal({
    "indexes": [
      "CREATE INDEX `idx_ez2xtbx5f9` ON `Sessions` (\n  `client`,\n  `language`\n)"
    ]
  }, collection)

  return app.save(collection)
}, (app) => {
  const collection = app.findCollectionByNameOrId("pbc_593012572")

  // update collection data
  unmarshal({
    "indexes": []
  }, collection)

  return app.save(collection)
})
