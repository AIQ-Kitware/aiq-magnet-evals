const {makeDeck, C, MONO, REPO, LEFT, WIDTH} = require('../layout.cjs');

module.exports = async function buildWhy() {
    const {text, rectangle, arrow, slide, card, band, notes, cover, coverBand, write} = makeDeck({
        title: 'Why aiq-magnet-evals?',
        subject: 'An adoption brief for technical leads running evaluations',
        filename: 'aiq-magnet-evals-why.pptx',
    });

    {
        const page = cover(
            'Why aiq-magnet-evals?',
            'Keep a reusable measurement and a readable record as evaluation work moves across tools and people.',
        );
        coverBand(page, 'An adoption brief for evaluation and infrastructure leads');
        notes(page,
            'Frame this as a decision about how to run and retain evaluations. The value depends on how often work is repeated, how many people need the output, and how much engine-specific glue the team maintains.',
            'README.md', 'docs/adrs/0001-package-boundary.md', 'docs/planning/architecture.md');
    }

    {
        const page = slide('The result has to outlive the script', 'A completed run creates work for the next person who opens it.');
        card(page, LEFT, 2.31, 5.9, 3.06, 'Questions at handoff',
            'Which task and model ran? Which samples were scored? Where are the native logs?');
        card(page, LEFT + 6.19, 2.31, 5.9, 3.06, 'One run bundle',
            'Resolved inputs, normalized records, coverage, and native files travel together.', C.teal);
        band(page, 'A teammate can inspect the saved result from an engine-free environment.');
        notes(page,
            'This is the recurring cost of bespoke glue. Every native format has its own reader and assumptions about what a score represents. The shared bundle carries a normalized view and the source artifacts for a deeper review. Coverage can be partial or unknown.',
            'docs/api.md#run-bundle-manifest-schema-1', 'docs/adrs/0004-run-artifacts-and-status.md');
    }

    {
        const page = slide('Reuse the work that already ran', 'A new readout can use the same resolved measurement.');
        card(page, LEFT, 2.59, 4.55, 2.7, 'One measurement',
            'A pinned task, model, and set of native scoring settings.', C.teal, C.tealLight);
        const views = [
            ['Accuracy readout', 'Select an existing metric.'],
            ['Sample review', 'Inspect the retained records.'],
        ];
        views.forEach(([title, detail], i) => {
            const y = 2.29 + i * 1.63;
            rectangle(page, 6.45, y, 6.26, 1.35, C.white, C.border);
            text(page, title, 6.67, y + 0.14, 5.8, 0.43, {fontSize: 23, bold: true, color: C.blue});
            text(page, detail, 6.67, y + 0.68, 5.8, 0.41, {fontSize: 19});
            arrow(page, 5.22, 6.4, y + 0.7);
        });
        band(page, 'A validated store hit avoids running the measurement again.');
        notes(page,
            'The Inspect quickstart executes on the first acquisition and reuses the same path on the second. Those are observed actions from a deterministic fixture. The package performs native resolution before looking in the store. Concurrent callers sharing a store and a reusable identity coordinate under the acquisition lock. A change to a computed scorer, task, or model revision may change the measurement.',
            'README.md#quickstart', 'docs/adrs/0003-identity-model.md',
            'docs/adrs/0011-single-flight-and-content-keyed-imports.md');
    }

    {
        const page = slide('Keep engine setup in the worker', 'Use the same acquisition interface across engine-specific environments.');
        const layers = [
            ['Planner or caller', 'Declare the work and select an environment.', C.blue],
            ['Native worker', 'Load the engine and resolve the request.', C.teal],
            ['Result reader', 'Verify the bundle and read its metrics.', C.blue],
        ];
        layers.forEach(([title, body, color], i) => {
            const x = LEFT + i * 4.14;
            card(page, x, 2.42, 3.79, 2.55, title, body, color);
            if (i < layers.length - 1) arrow(page, x + 3.82, x + 4.1, 3.57);
        });
        band(page, 'One team can prepare commands while another environment runs them.');
        notes(page,
            'This separation matters when engine dependencies conflict or only the execution host has the native environment. Command construction uses declared inputs. At runtime the worker uses its engine and task dependencies. For adoption, pick a tested engine, task, and provider combination and use the pinned environment instructions.',
            'docs/planning/architecture.md', 'docs/adrs/0013-offline-command-planning.md',
            'docs/planning/phase1-capabilities.md', 'docs/release-gate.md');
    }

    {
        const page = slide('When does it earn its place?', 'Look for a recurring cost you can check in a pilot.');
        const criteria = [
            ['Repeated measurements', 'Several jobs or readers return to the same evaluation.'],
            ['Handoffs and review', 'Another person needs the scores, coverage, or native record.'],
            ['Separate runtimes', 'Evaluation engines or execution hosts need different environments.'],
        ];
        criteria.forEach(([title, detail], i) => {
            const y = 2.26 + i * 1.08;
            rectangle(page, LEFT, y, WIDTH, 0.91, C.white, C.border);
            text(page, title, LEFT + 0.22, y + 0.09, 4.39, 0.73, {
                fontSize: 22, bold: true, color: C.blue,
            });
            text(page, detail, LEFT + 4.73, y + 0.09, 7.12, 0.73, {fontSize: 19});
        });
        band(page, 'Check that your task, provider, and native outputs fit a supported adapter.');
        notes(page,
            'The commitment is a pinned native worker and explicit request provenance. A task with missing revision information can still run, with a fresh attempt. Check a representative bundle for the metric and native detail your reviewers need. The capabilities matrix and the Harbor ledger describe tested scope.',
            'docs/api.md#request-schema-1', 'docs/planning/phase1-capabilities.md',
            'docs/planning/harbor-evidence.md');
    }

    {
        const page = slide('Pilot one existing evaluation', 'Use a known request and pass the result to a second reader.');
        const pilot = [
            ['Run it', 'Use the tested worker and save the run bundle.'],
            ['Repeat it', 'Check for reused on the same request and store.'],
            ['Hand it off', 'Ask a teammate to read coverage and trace a score.'],
        ];
        pilot.forEach(([title, detail], i) => {
            const x = LEFT + i * 4.14;
            card(page, x, 2.34, 3.79, 2.69, title, detail, i === 1 ? C.teal : C.blue);
        });
        rectangle(page, LEFT, 5.41, WIDTH, 0.61, C.dark);
        text(page, 'aiq-magnet-evals show BUNDLE', LEFT + 0.19, 5.48, WIDTH - 0.38, 0.45, {
            fontFace: MONO, fontSize: 17, color: C.light,
        });
        text(page, 'Open the README quickstart', LEFT, 6.28, WIDTH, 0.39, {
            fontSize: 19, bold: true, color: C.blue, hyperlink: {url: REPO + '#quickstart'},
        });
        notes(page,
            'A useful pilot outcome is one documented execution, a verified reuse, and a successful handoff to a reader without the engine. Use the quickstart to learn the workflow, then try a real evaluation your team already understands. Compare facts such as the reported action, resolved request, and retained coverage.',
            'README.md#quickstart', 'examples/inspect_generation_request.json', 'docs/api.md');
    }

    await write();
};
