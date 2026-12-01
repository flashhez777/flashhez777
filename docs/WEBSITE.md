# FLASH Onyx-Dark Website

The repository includes a dependency-free static website at the repository root.

## Local preview

Run from the repository root with Python 3:

```bash
python3 -m http.server 8000
```

Open `http://localhost:8000`. The site loads the checked-in assets and `data/live-telemetry.json` using relative paths, so the same build works under the project-site path on GitHub Pages.

## Production publishing

The `.github/workflows/pages.yml` workflow validates the site, stages only the required website files, uploads the Pages artifact, and deploys it from `main`.

For the first deployment, open the repository's **Settings → Pages** and select **GitHub Actions** as the publishing source under **Build and deployment**. After that, pushes to `main` and manual workflow runs publish the static site.

Expected project-site address: `https://flashhez777.github.io/flashhez777/`.

The site uses a same-origin Content Security Policy, local CSS/JavaScript and local visual assets. The telemetry panel fetches only the committed same-origin JSON snapshot. The site is independent of the Cloudflare Worker. It does not expose Worker APIs, local environment files, credentials, or the `worker/.wrangler` state. The Worker remains a local development runtime.

## Data flow

The telemetry section fetches the committed `data/live-telemetry.json` snapshot at page load. GitHub Actions owns that data file; the browser does not call private endpoints or require a token. The page labels the values as a snapshot rather than a live stream.

## Design

The Onyx Dark system uses deep onyx and near-black surfaces, ash-silver type, muted mauve/violet atmosphere and controlled garnet accents. It uses the repository's existing animated vector space hero and visual assets, with responsive layouts and reduced-motion behavior.

## Validation

Run:

```bash
python3 -m unittest discover -s scripts -p "test_website.py" -v
```

The test suite checks required site files, document structure, internal links/assets, security-sensitive markup, relative asset loading and reduced-motion support.
