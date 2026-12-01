# Data tools

Install the project and development dependencies from the repository root:

```bash
python -m pip install -e ".[dev]"
```

Validate a bundle:

```bash
space-data validate model/examples/solar-system-structure.json
```

Merge another canonical JSON bundle without overwriting existing records:

```bash
space-data merge-json incoming.json --into data/catalog.json
```

The merge command validates the complete merged bundle before writing it. A record with an existing ID and different content is rejected rather than silently overwritten.

The validator checks JSON Schema constraints, duplicate IDs, and references between objects, measurements, relationships, sources, and reference frames. It does not determine whether a scientific claim is true; that requires source review.
