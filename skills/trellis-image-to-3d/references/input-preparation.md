# Prepare a TRELLIS view

Choose one large view without adjacent objects, text, shadows or swatches.
Run the installed client with an interpreter that has Pillow.

```sh
python3 scripts/trellis_client.py --prepare-image SHEET.png \
  --prepare-output-dir DIR --crop-box LEFT,TOP,RIGHT,BOTTOM --output-stem view
```

Inspect `view_alpha.png` on light and dark backgrounds for holes, missing
parts and fine edges. The default preserves usable source transparency.
Opaque inputs use the connected neutral-border mask. Force that method with
`--alpha-mode neutral-border` only for a neutral background with unusable alpha.

If the object erodes, lower `--alpha-sat-threshold` or narrow the value
range (`--alpha-value-min` / `--alpha-value-max`). If background survives, tighten the crop before increasing the
threshold. The mask removes only eligible pixels connected to a border.

Use the checked alpha image first. Fall back to the neutral RGB
`view_crop.png` if the mask damages the object. Keep
`view_prepare-run.json` with the generation record.
