# Quarantined legacy tests
These were written for the pre-2.0 C-like language (braces, semicolons, `int x;`).
They fail against NeuroLang 2.0 syntax and are excluded from collection (see pytest.ini).
Port them one file at a time: rewrite the source snippets in NeuroLang, move the file back to `tests/`.
