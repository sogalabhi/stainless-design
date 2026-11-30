"""The normal method of EN 1993-1-4:2025 (not the CSM): classification (7.5), effective widths
(8.2.2) and the cross-section resistances (8.2.3, 8.2.4).

``plates`` holds the factors and the plate model, ``classification``, ``effective`` and
``resistance`` the rules, ``templates`` the link to the section templates of the CSM engine. The
comparison study (``stainless_csm.comparison.en_normal``) builds its own geometry from the
catalogue sections and uses the same rules. Nothing here imports from ``comparison``.
"""
