# How this profile works

Every image on the profile is an SVG drawn by the Python code in `generator/`
(standard library only, nothing to `pip install`) and committed to `profile/`
(dark) and `profile/light/` (light). The README switches between them with
`<picture>` + `prefers-color-scheme`. No external image services.

`.github/workflows/generate-stats.yml` regenerates everything daily at
03:00 UTC, on every push to `main`, and on demand (Actions → "Generate GitHub
Stats" → Run workflow).

## One-time setup: the `PAT_1` secret

The stats, streak, languages, trophies, activity, weekday, growth and snake
cards read user-level data that the built-in `GITHUB_TOKEN` cannot see.

1. Create a **classic** token at https://github.com/settings/tokens/new
   with scopes **`repo`** and **`read:user`**.
   Fine-grained tokens do **not** work: GitHub returns FORBIDDEN on
   stargazer counts and hides private contributions.
2. Repo → **Settings → Secrets and variables → Actions** → secret `PAT_1`.
3. Actions → "Generate GitHub Stats" → **Run workflow**.

When the token expires, the cards silently freeze at their last state. Set a
calendar reminder for the expiry date and rotate `PAT_1` before it.

## Where the content lives

| What | File |
|---|---|
| Hero: name, rotating lines, availability | `generator/gen_header.py` (`PHRASES`) |
| Terminal intro | `generator/gen_terminal.py` (`lines`) |
| Hackathon results, paper, Avishkar | `generator/gen_achievements.py` (`RESULTS`, `RECOGNITION`) |
| Job and work products | `generator/gen_experience.py` (`PRODUCTS`) |
| Project cards | `generator/gen_projects.py` (`PROJECTS`) + star lookup in `generator/data.py` (`_get_all_project_stars`) |
| Tech stack | `generator/gen_tech.py` (`tech_groups`) |
| Section banners | `generator/gen_sections.py` |
| Brand icons (simple-icons paths) | `generator/icons.py` |

Facts mirror the resume and https://omkar-kadam.vercel.app — update them
together. Adding a project card = one entry in `PROJECTS`, one in
`_get_all_project_stars`, and a `<picture>` pair in `README.md`.

## Preview locally

```bash
python3 generator/generate_all.py --mock --out-dir /tmp/profile-preview
```

`--mock` uses fixture data and never touches `profile/history.json`. A real
local run (no `--mock`) works too, but a personal `gh` token usually can't
see private contributions, so let CI produce the committed stats cards.

## Rules learned the hard way

- SVG animations must be **opacity-only** (or clip-path) on anything
  positioned with a `transform` attribute: CSS transform keyframes override it.
- GitHub serves these SVGs as images: no scripts, no external fonts, and
  browsers pause their animations while off-screen.
- Glyphs with cut-outs need `fill-rule="evenodd"`.
