# aiq-magnet-evals presentations

Choose the deck by what the audience needs to do next. Each deck stands
alone and has speaker notes with repository source references.

| Deck | Audience | Takeaway | Slides | Build |
| --- | --- | --- | ---: | --- |
| Who is aiq-magnet-evals for? | New evaluation collaborators and reviewers | Find your role, the artifact you need, and where to start. | 6 | `npm run build:who` |
| What is aiq-magnet-evals? | Technical newcomers | Follow a request through native execution or reuse to a saved run bundle. | 8 | `npm run build:what` |
| Why aiq-magnet-evals? | Leads weighing adoption | Decide whether reuse, handoffs, or separate runtimes justify a pilot. | 6 | `npm run build:why` |

## Build

With Node.js 20+ and npm, run from the repository root:

```sh
cd presentations/aiq-magnet-evals
npm ci
npm run build
```

The suite writes `aiq-magnet-evals-who.pptx`, `aiq-magnet-evals-intro.pptx`
(What), and `aiq-magnet-evals-why.pptx` under `build/`. The slide elements
are editable PowerPoint text and shapes. With LibreOffice installed,
`npm run pdf` generates a PDF for each deck. The build can run offline
after dependency installation.

Slide content and notes live in [decks/](decks/), with shared styles and
drawing functions in [layout.cjs](layout.cjs). The decks refer to the
[README quickstart](../../README.md#quickstart) for a small working
evaluation. Building the decks does not run the example.
