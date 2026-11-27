# Lineagemap Model Docs — complete V knowledge base example app

Clone it. Run it. Own it. **Lineagemap Model Docs** is a complete, Apache-2.0-licensed knowledge base app in V — full source, demo data included. Lineagemap Model Docs is a dbt-docs-style catalog for analytics teams: a signed-in user browses seeded warehouse models, opens a model to read its columns and descriptions, sees its upstream and downstream lineage lis…. Self-host Lineagemap Model Docs on your own infrastructure, or open it on [cenius.ai](https://cenius.ai/marketplace/p/lineagemap-model-docs?ref=gh&utm_campaign=lineagemap-model-docs-vlang) to request changes and get a Lineagemap Model Docs fresh build.


[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE) ![Stack](https://img.shields.io/badge/Stack-V-3b82f6) [![Built with cenius.ai](https://img.shields.io/badge/Built%20with-cenius.ai-8b5cf6)](https://cenius.ai)

[![Open in cenius.ai](https://img.shields.io/badge/▶%20Open%20%26%20edit%20in-cenius.ai-8b5cf6?style=for-the-badge)](https://cenius.ai/marketplace/p/lineagemap-model-docs?ref=gh&utm_campaign=lineagemap-model-docs-vlang)

> **▶ [Open & edit in cenius.ai](https://cenius.ai/marketplace/p/lineagemap-model-docs?ref=gh&utm_campaign=lineagemap-model-docs-vlang)** — one click to an editable workspace: describe changes in plain English, get an instant preview, one-click deploy and host. Modifications made on the platform come with full rebrand & relicense rights.

_Local clone? See [Quick start](#quick-start) below. cenius.ai is the zero-setup path._

## Demo

![Lineagemap Model Docs — knowledge base app](.github/media/poster.png)

![Lineagemap Model Docs demo — knowledge base app built with V](.github/media/hero_flagship.gif)

▶ **[See it in action](https://cenius.ai/marketplace/p/lineagemap-model-docs?ref=gh&utm_campaign=lineagemap-model-docs-vlang)** — full demo on the project page · [MP4](.github/media/demo.mp4)

## Screenshots

<img src=".github/media/shot-1.png" width="32%" alt="Lineagemap Model Docs knowledge base app screenshot 1"/> <img src=".github/media/shot-2.png" width="32%" alt="Lineagemap Model Docs knowledge base app screenshot 2"/> <img src=".github/media/shot-3.png" width="32%" alt="Lineagemap Model Docs knowledge base app screenshot 3"/>

## Quick start

```bash
./install.sh   # installs dependencies + seeds demo data
```

See [`INSTALL.md`](INSTALL.md) for full setup and usage instructions.

## Features

- Email/password authentication with a seeded demo account
- Seeded model catalog
- Model detail with columns and descriptions
- Upstream and downstream lineage lists
- Test results per model
- Search across models and columns
- Model and column authoring (CRUD)
- Overview dashboard

## Architecture

`./install.sh` gets you from a fresh clone to a running instance with sample data in a single step. The V codebase (66 files) is self-contained — no external services needed to evaluate it. Top-level layout: `app/`, `tests/`. Full setup details: [`INSTALL.md`](INSTALL.md).

## Usage guide

A short walkthrough of everything the running app does. Start the server
(`uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"`) and sign in as
`cenius@cenius.ai` / `cenius`.

### Sign in and sign up

`/login` is a centred card with the demo credential printed on it and a button that
fills the form. Passwords can be revealed with the show/hide toggle. Every failed
sign-in returns the same message — "Email or password is incorrect." — so the form
cannot be used to discover which addresses have accounts.

`/signup` validates the address and requires at least 8 characters, and reports
"already registered" beside the email field instead of failing with an error page.
Signing up signs you straight in. Any signed-in account can read and edit the shared
catalog.

### Overview (`/`)

The landing page after sign-in: counts of models, columns, passing tests and failing
tests, the quick-search box, and the five most recently updated models. Typing
`revenue` and pressing Enter lands on `/models?q=revenue`. Submitting it empty opens
the full catalog. If the catalog were empty, the page would invite you to create the
first model.

### Catalog (`/models`)

_Full guide: [`USAGE.md`](USAGE.md)_

## FAQ

### How do I self-host Lineagemap Model Docs?

Clone this repository and run `./install.sh`, then start the app as described in [`INSTALL.md`](INSTALL.md). Lineagemap Model Docs is fully self-hostable — no external services are required to try it.

### How is Lineagemap Model Docs built technically?

V. The full source in this repository is exactly what the app runs. Highlights include seeded model catalog.

### Is it possible to white-label Lineagemap Model Docs for a client?

Yes. You can edit the source directly under the MIT license, or [remix it on cenius.ai](https://cenius.ai/marketplace/p/lineagemap-model-docs?ref=gh&utm_campaign=lineagemap-model-docs-vlang) — the platform route grants full rebrand and relicense rights over your derivative.

### Can I build a business on Lineagemap Model Docs?

Confirmed free for commercial use — MIT terms let you incorporate, resell, or ship it in any product. [LICENSE](LICENSE).

### How can I customize Lineagemap Model Docs without editing code?

Yes — [load it on cenius.ai](https://cenius.ai/marketplace/p/lineagemap-model-docs?ref=gh&utm_campaign=lineagemap-model-docs-vlang), describe the change in plain English, and you get back a fresh build with your modification applied.

## License & rebranding

Released under the [Apache License 2.0](LICENSE) (© 2026 Cenius AI) — free for personal and commercial use. The Cenius name/logo are trademarks (see NOTICE).

**Need a customized version?** [Remix this app on cenius.ai](https://cenius.ai/marketplace/p/lineagemap-model-docs?ref=gh&utm_campaign=lineagemap-model-docs-vlang) — modifications made on the platform come with **full rebrand & relicense rights** over your derivative.

## Built with cenius.ai

This entire application — code, design, seeded demo data — was generated on **[cenius.ai](https://cenius.ai)** from a plain-English description.

- 🚀 [Build your own app on cenius.ai](https://cenius.ai)
- 🎛️ [Remix Lineagemap Model Docs on the marketplace](https://cenius.ai/marketplace/p/lineagemap-model-docs?ref=gh&utm_campaign=lineagemap-model-docs-vlang) — open it in a workspace, prompt for changes, and ship your own version.

More open-source apps: [the Cenius-ai catalog](https://github.com/Cenius-ai) · [showcase index](https://github.com/Cenius-ai/showcase)
