# DENVORYX Engineering – Pump Sizing Calculator v0.5

This update completes the visible bilingual layer for the existing prototype UI.

## Changes
- All form labels and tab titles switch between Persian and English.
- Combo-box choices display translated labels while retaining canonical internal values, so calculations and saved project data remain stable.
- Window direction switches RTL/LTR.
- Brand header, action buttons, status text, save/open dialogs, calculation messages, and result headings are localized.
- Switching language does not clear or rewrite entered values.

## Run
Use the existing virtual environment and the same dependency requirements as v0.4:

```cmd
..\.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m app.main
```

This is still a prototype UI. It does not yet provide a fully localized PDF/Excel report generator, multi-segment editor, fittings catalog, or complete Persian localization of all engineering warning text.
