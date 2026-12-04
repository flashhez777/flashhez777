# FLASH Origin System Website

The repository includes a dependency-free static website at the repository root and a Node.js 22+ toolchain for secure local preview, validation, tests and static production builds. Node.js tooling uses only built-in modules; it does not add a runtime dependency to the published page.

## Local preview

Run from the repository root:

~~~bash
npm run dev
~~~

Open http://127.0.0.1:8000. The Node.js preview server binds to loopback by default, serves only the public website allowlist, blocks repository internals and traversal paths, disables directory listings, and sets defensive response headers.

To change the port, use the command for your shell:

~~~powershell
$env:PORT = "8081"
npm run dev
~~~

~~~bash
PORT=8081 npm run dev
~~~

The site loads checked-in assets and data/live-telemetry.json through relative same-origin paths, so the static build also works under the GitHub Pages project-site path.

## Node.js commands

- npm run dev — start the loopback-only local preview server.
- npm run validate — validate source assets and site contracts.
- npm test — run Node.js server and tooling tests.
- npm run build — create the GitHub Pages-ready _site/ directory.
- npm run check — validate and run the Node.js test suite.

## Production publishing

The .github/workflows/pages.yml workflow runs Python regression suites, validates and tests the Node.js tooling, builds the static artifact, uploads the Pages artifact, and deploys it from main.

For the first deployment, open the repository's Settings → Pages and select GitHub Actions as the publishing source under Build and deployment. After that, pushes to main and manual workflow runs publish the static site.

Expected project-site address: https://flashhez777.github.io/flashhez777/.

The site uses a same-origin Content Security Policy, local CSS/JavaScript and local visual assets, including the adaptive Origin System motion controller. The telemetry panel fetches only the committed same-origin JSON snapshot. The site is independent of the Cloudflare Worker. It does not expose Worker APIs, local environment files, credentials, or the worker/.wrangler state. The Worker remains a local development runtime.

## Data flow

The telemetry section fetches the committed data/live-telemetry.json snapshot at page load. GitHub Actions owns that data file; the browser does not call private endpoints or require a token. The page labels the values as a snapshot rather than a live stream.

## Design

The Origin System uses midnight navy, blue-gunmetal surfaces, starlight typography, ion-cyan and electric-blue energy, restrained Void violet, and Orokin-gold details, with a restrained Node.js green status accent on the flight-deck bridge. The hero loads the standalone `assets/flash-fallen-orbiter-4k.svg` player in a same-origin iframe. The SVG video player references the separately committed H.264 MP4 and 4K WebP poster without re-encoding or duplicating the media bytes, preserving its encoded visual quality. The video is 3840 × 2160, 16:9, 24 FPS and 144 frames. The motion treatment adds a Lanczos upscale, seamless navigation-hologram rings, subtle rising motes, twinkling canopy particles and a restrained solar shimmer while preserving the bridge composition. It is a 4K upscaled motion treatment, not a native 3D render. The push-triggered `.github/workflows/orbiter-motion.yml` workflow regenerates and publishes the MP4 and 4K WebP poster from the checked-in reference. A separate Blender workflow remains available for a future native 3D scene. The 4K WebP poster remains visible when reduced motion is requested. The MP4 and poster were extracted from the supplied standalone SVG and their Git object hashes were verified against those exact source assets; the repository uses linked local media to avoid duplicating several megabytes of encoded video inside another file. Page-wide motion adds a responsive canvas starfield, scroll-triggered reveals, animated telemetry and interface details, and anchor-arrival feedback. Motion adapts to reduced-motion preferences, hardware hints, data-saving connections and page visibility; all assets remain same-origin.

## Validation

Run:

~~~bash
npm run validate
npm test
npm run build
python3 -m unittest discover -s scripts -p "test_website.py" -v
python3 -m unittest discover -s scripts -p "test_profile_svgs.py" -v
~~~

The Node.js validator checks the 4K cockpit SVG structure, internal references, Node.js bridge marker, same-origin page assets and build configuration. The Node.js tests exercise the local preview server, including allowed assets, blocked repository internals and HTTP method handling. The Python suites provide strict XML parsing and wider repository regression coverage. npm run build writes only the static publication allowlist to _site/; Node.js is a build-time and local-development tool, not a browser runtime.


## Automatically refreshed profile assets

The Fallen Silver contribution SVG is refreshed on a 15-minute GitHub Actions schedule using the GraphQL contribution calendar. The same run aggregates exact byte counts from each public, non-fork repository owned by the profile account through the GitHub REST Languages API, updates the embedded language panel, and renders `profile-3d-contrib/profile-languages.svg`. GitHub may delay scheduled jobs; this is frequent automated refresh, not an instantaneous event stream. The generated JSON language totals stay in repository data and are not published as a separate website endpoint.

The automatic motion-hero workflow uses the checked-in reference image to generate a six-second, 144-frame H.264 loop at 24 FPS and a 3840 × 2160 WebP poster. The output is a 4K UHD upscale from the checked-in source image, with square pixels and a true 16:9 display ratio. It adds restrained animated canopy particles, slowly rotating navigation hologram arcs, floating motes and a breathing solar glow. The source composition remains fixed to avoid distortion. The workflow verifies the encoded dimensions, frame count, frame rate, aspect ratio and duration before committing the MP4 and poster; the SVG references that same-origin MP4 so no second copy or re-encoding is required. The separate Blender workflow can generate a native 3D scene; that output is not claimed by the image-motion workflow.
