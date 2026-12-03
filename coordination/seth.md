Browser v1 added in new files. Original Python experiment and inventory remain unchanged. Expanded modeled assets are under assets/candy. Browser implementation has a separate visual evaluator, not a replacement for run.py.

QD v2: additive export fields selectionStatus, silhouette, visual.embedding, qdDescriptor, audit[].diversity; unchanged existing rating UI fields and catalog IDs. No edits to rating/ or ratings/.

Morphology v3: catalog IDs and export schema preserved; estimated geometry changes, item.geometry_version=2, item.morphology and audit[].materials added. Compare versions before combining ratings. Jaden's modules untouched.

Morphology v4: versioned catalog fetch, actual mesh thumbnails, morphology filter and visible showcase; preserved Jaden's human-link integration.

Morph5: recursive defaults for legacy/partial rules; preserve extra settings, human-link, blueprints and ads. No edits to Jaden's modules.

Quality6: visible scoring controls, optional recognition/fidelity, fixed audit alignment; human-link, blueprints and ads preserved. No changes to rating data or API.
