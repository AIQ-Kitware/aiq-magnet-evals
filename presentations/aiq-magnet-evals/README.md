# aiq-magnet-evals presentations

Start with the technical overview to follow a working Inspect evaluation
from a MAGNET recipe to its saved bundle. The decks have speaker notes with
source references.

| Deck | Audience | Takeaway | Slides | Build |
| --- | --- | --- | ---: | --- |
| MAGNET benchmark execution | MAGNET users and developers | Configure and run a benchmark, find the results, and understand which formats MAGNET and Every Eval Ever use. | 13 | `npm run build:technical` |
| Who is aiq-magnet-evals for? | New evaluation collaborators and reviewers | Find your role, the artifact you need, and where to start. | 6 | `npm run build:who` |
| What is aiq-magnet-evals? | Technical newcomers | Follow an example request through native resolution, reuse or execution, and bundle readout. | 9 | `npm run build:what` |
| Why aiq-magnet-evals? | Leads weighing adoption | Decide whether reuse, handoffs, or separate runtimes justify a pilot. | 6 | `npm run build:why` |

## Build

With Make, Node.js 20+, npm, and LibreOffice, run from the repository root:

```sh
cd presentations/aiq-magnet-evals
make
```

`make` installs the locked npm dependencies and writes editable PowerPoints
and PDFs under `build/`. The technical overview uses the filename stem
`aiq-magnet-evals-technical-overview`. The What deck uses
`aiq-magnet-evals-intro`. Subsequent builds can run offline after dependency
installation. For PowerPoints alone, use `npm ci` and `npm run build`.

Git tracks the slide sources and build files. Generated decks and
`node_modules/` are ignored.

Slide content and notes live in [decks/](decks/), with shared styles and
drawing functions in [layout.cjs](layout.cjs). The decks refer to the
[README quickstart](../../README.md#quickstart) for a small working
evaluation. Building the decks does not run the example.
