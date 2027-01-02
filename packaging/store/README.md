# Microsoft Store listing assets

Static Store listing artwork for GUISkinDose, derived from the app icon identity
at `src/guiskindose/gui/static/guiskindose_icon.svg`.

| File | Size | Use |
| --- | --- | --- |
| `guiskindose_store_logo_2160x2160.png` | 2160 × 2160 (1:1) | Microsoft Store 1:1 Store logo: centered icon-only artwork on a near-black navy background |
| `guiskindose_store_poster_1440x2160.png` | 1440 × 2160 (2:3 portrait, Partner Center "9:16" poster art slot) | Microsoft Store poster art: title and subtitle "Peak skin dose estimation / for research and QA" at the top, with a shortened beam |
| `guiskindose_store_app_tile_300x300.png` | 300 × 300 (1:1) | Microsoft Store app tile icon on the same near-black navy background, with a 39 px side margin |
| `guiskindose_store_superhero_3840x2160.png` | 3840 × 2160 (16:9) | Microsoft Store Super hero art, text-free, with a shortened beam |

All PNGs are opaque RGB, contain no patient or user data, and use only the
project's synthetic icon and text artwork. The poster and Super hero art keep
their title/key scene above the bottom third, where the Store may apply
text/gradient overlays; the poster's subtitle is at the top and its beam is
shortened for the same reason. The Super hero art contains no title or text per
Microsoft Store guidance. The 1:1 logo and app tile keep the full beam.

The generator reads the gradients and shapes from the icon SVG, so icon edits
carry over when the PNGs are regenerated. Only the backdrop glow, layout, text,
and the poster/Super hero beam override live in the generator.

To regenerate after an icon or layout change (run on macOS with Avenir Next
installed so the title typography matches the committed assets):

```bash
uv run --no-sync python packaging/store/generate_store_logos.py
```

Then update the SHA-256 entries in `dev-docs/approved_asset_inventory.json`,
run `python scripts/render_asset_inventory.py --write`, and review the rendered
PNGs before committing.
