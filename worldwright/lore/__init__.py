"""Lore told from a saved settlement history.

`document.regional_lore` sifts the history for situations worth telling (`sift`), applies authored
modules (`modules`) and returns the document that `document.save` writes as `lore.json.gz`
(schema `worldwright-lore/1`). `reader.LoreFile` reads that file with the
Python standard library alone, so a downstream tool can copy `reader.py` on its own.
"""
