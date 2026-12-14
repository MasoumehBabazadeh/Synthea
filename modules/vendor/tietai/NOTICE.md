# Vendored modules - TIET-AI/tietai-synthea (PySynthea)

These 15 Generic Module Framework files are copied unmodified from
https://github.com/TIET-AI/tietai-synthea (commit 0e8e593, 2026-11-28,
`src/synthea/resources/modules/`), licensed under the Apache License 2.0.

The [module catalog](../gmf/catalog.json) records the revision and blob IDs used for build verification. The pipeline keeps the vendored files intact. It applies local onset rules to 14 of the 15 modules at build time. Pneumonia retains its upstream onset. See [vendor settings](../../../config/epidemiology/vendor_modules.yaml) for the disease-specific definitions.
