# Translations

Each `.tsv` file uses `|` as the separator. Columns are English, German, Spanish, French, Japanese, Korean, Polish, Brazilian Portuguese, Russian, Simplified Chinese, and Traditional Chinese. Keep placeholders such as `{name}` intact. `aliases.json` reuses translations for equivalent labels; regional variants are applied by the generator.

Run `python Source/tools/build_localizations.py` from the project root after editing. It generates the offline catalogs for the mod and Hub.

Automatic is the default. HOTW and the connected Hub follow BeamNG's language. The standalone Hub follows the browser's language. Each stores its language preference independently.
