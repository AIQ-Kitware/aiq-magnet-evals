# What is aiq-magnet-evals?

An eight-slide introduction for evaluation researchers, pipeline maintainers,
and people integrating native evaluation engines. Allow about eight minutes.
Each slide has speaker notes with repository source references.

## Build

With Node.js 20+ and npm, run from the repository root:

```sh
cd presentations/aiq-magnet-evals
npm ci
npm run build
```

Open `build/aiq-magnet-evals-intro.pptx` in PowerPoint or Impress. With
LibreOffice installed, `npm run pdf` also generates a PDF in `build/`.
The slide elements are editable PowerPoint text and shapes. The build can
run offline after dependency installation.

Slide content and notes live in [build.cjs](build.cjs). The closing example
uses the [README quickstart](../../README.md#quickstart), which sets up the
CLI and Inspect worker. Building the deck does not run the example.
