# Datasets directory

- `raw/` — datasets exactly as downloaded from their source. Not committed to git.
- `processed/` — cleaned and feature-engineered outputs produced by `scripts/` and
  `ai/*/` preparation code. Not committed to git.
- `reference/` — small committed artifacts: dataset manifests (source URL, license,
  download command, checksum), crop catalog reference data, and vocabulary files.

Rules:

1. Never commit large data files; commit manifests describing how to reproduce them.
2. Every training run must record which manifest version (and therefore which dataset) it
   used; model results are only reported alongside that lineage.
3. No synthetic or fabricated data may be labeled as real. Simulated sensor data used for
   development is labeled `simulated` end to end (see
   `documentation/SENSOR_DATA_INTERFACE.md`).
4. Licensing is checked before a dataset enters `raw/`; the outcome is noted in its
   manifest. Datasets whose license does not permit our use are excluded.
