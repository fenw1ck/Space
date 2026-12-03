# three.js (vendored)

- Release: r186 (npm package `three@0.186.0`)
- Files: `three.module.js` and `three.core.js` from the package's `build/` directory, unmodified, plus `LICENSE` (MIT).
- Package tarball SHA-1 `08f70ce80dffa9247a567b421165bec630e86f8d`, matching the npm registry's `dist.shasum` for `three@0.186.0`.
- File SHA-256:
  - `three.module.js`: `9052042d676cb0fdc1ddfefe193053f34b7ac0513a616fdac4535d49987812ea`
  - `three.core.js`: `9edde002b066a9a05676a6127f67735b62baf399bdea529f2f7e31657da769e6`

Pinned and vendored so the deployed site does not depend on a CDN and upgrades happen on purpose (see `docs/engine-design.md`). To upgrade: replace both files from the new release's `build/` directory, update this file, and run the engine tests and the parity checklist.

Pages load it through an import map:

```html
<script type="importmap">{"imports": {"three": "./vendor/three/three.module.js"}}</script>
```
