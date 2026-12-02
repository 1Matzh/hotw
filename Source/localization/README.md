# Translations

Each `.tsv` file uses `|` as the separator. Columns are English, German, Spanish, French, Japanese, Korean, Polish, Brazilian Portuguese, Russian, Simplified Chinese, and Traditional Chinese. Keep placeholders such as `{name}` intact. `aliases.json` reuses translations for equivalent labels; regional variants are applied by the generator.

Run `python Source/tools/build_localizations.py` from the project root after editing. It generates the offline catalogs for the mod and Hub.

The mod and the Hub default to English. The automatic option follows BeamNG's language when connected. The standalone Hub uses the browser language for automatic selection. Each stores its language preference independently.
