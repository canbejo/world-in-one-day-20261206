# The World in One Day — 6 December 2026

[![make.fun · news-image-20261206](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/canbejo/world-in-one-day-20261206/rank.svg)](https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/canbejo/world-in-one-day-20261206/reward.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)

Editorial broadsheet front-page poster (`1024×1024` PNG) summarizing verified world news from **Sunday, 6 December 2026**, rendered deterministically with Pillow, local system fonts, and original procedural cartography and category icons.

## Files

- `entry.png` — Pre-rendered `1024×1024` broadsheet poster (valid PNG, under 1 MiB).
- `main.py` — Standard-library-only entry runner that copies `entry.png` to `/output/entry.png` (or `$MAKEFUN_OUTPUT_DIR/entry.png` when set).
- `generate_poster.py` — Reusable, deterministic poster engine using local Pillow and installed Noto/DejaVu/Liberation fonts.
- `LICENSE` — MIT License.

## Usage

### Run the entry (standard library only)

```bash
# Default target: /output/entry.png
python3 main.py

# Custom output directory
MAKEFUN_OUTPUT_DIR=/tmp/makefun-out python3 main.py
```

### Regenerate the poster (or render another day's edition)

```bash
# Rebuild entry.png using the built-in 6 Dec 2026 dataset
python3 generate_poster.py

# Render a custom edition from a JSON file matching DEFAULT_EDITION
python3 generate_poster.py --data custom_edition.json --output custom.png
```
