const {makeDeck, C, MONO, REPO, LEFT, WIDTH} = require('../layout.cjs');

module.exports = async function buildWho() {
    const {text, rectangle, arrow, slide, card, band, notes, cover, coverBand, write} = makeDeck({
        title: 'Who is aiq-magnet-evals for?',
        subject: 'A role guide for people producing, scheduling, integrating, and reviewing evaluations',
        filename: 'aiq-magnet-evals-who.pptx',
    });

    {
        const page = cover(
            'Who is aiq-magnet-evals for?',
            'An evaluation moves from a research question to a runnable request to a result someone else can inspect.',
        );
        coverBand(page, 'Find your part of the workflow and what you hand to the next person.');
        notes(page,
            'This is a role guide for people joining or collaborating on evaluation work. One person may play several roles. Ask which responsibility brought the audience here, then spend more time on that slide.',
            'README.md', 'docs/planning/architecture.md', 'docs/adrs/0006-scheduler-and-magnet-boundary.md');
    }

    {
        const page = slide('Researchers define the measurement', 'Start with the task, the model, and what the engine should score.');
        card(page, LEFT, 2.33, 5.9, 3.04, 'Bring a request',
            'Name the task and data revision, model binding, and settings. Select a native worker for the engine.');
        card(page, LEFT + 6.19, 2.33, 5.9, 3.04, 'Hand off a run bundle',
            'Use the CLI or Python to obtain a result. Share the bundle with the person interpreting it.', C.teal);
        band(page, 'Start with the README quickstart and one small evaluation.');
        notes(page,
            'The request describes what is measured. Credentials and operational endpoint addresses belong in the execution context or environment. If someone else wants to interpret the run, give them the bundle that includes the resolved request and native outputs.',
            'README.md#quickstart', 'docs/api.md#request-schema-1', 'docs/adrs/0003-identity-model.md');
    }

    {
        const page = slide('Pipeline maintainers organize the jobs', 'Start with the declared work for each node in the campaign.');
        const steps = [
            ['Plan', 'Render commands from recipe inputs.', C.blue],
            ['Acquire', 'Let the running job resolve and obtain its result.', C.teal],
            ['Publish', 'Expose the node output for MAGNET readout.', C.blue],
        ];
        steps.forEach(([title, detail, color], i) => {
            const x = LEFT + i * 4.14;
            card(page, x, 2.42, 3.79, 2.6, title, detail, color);
            if (i < steps.length - 1) arrow(page, x + 3.82, x + 4.1, 3.58);
        });
        band(page, 'MAGNET and kwdagger own campaign scheduling and job dependencies.');
        notes(page,
            'A pipeline maintainer supplies scheduler, container, and worker settings for each job. Use the declared configuration to build the graph. The generated job resolves native facts and checks the store when it runs. Completed scheduler outputs use ordinary existence checks. The evaluator handles acquisition of one evaluation.',
            'docs/planning/aiq-magnet-integration-plan.md', 'docs/adrs/0006-scheduler-and-magnet-boundary.md',
            'docs/adrs/0013-offline-command-planning.md');
    }

    {
        const page = slide('Reviewers inspect the evidence', 'Start with the bundle path from the person who ran the evaluation.');
        const questions = [
            ['What ran?', 'Check resolved inputs and the measurement identity.'],
            ['What was covered?', 'Read the execution status and sample counts.'],
            ['Can I trace the score?', 'Follow normalized records to the retained native files.'],
        ];
        questions.forEach(([title, detail], i) => {
            const y = 2.3 + i * 0.99;
            rectangle(page, LEFT, y, WIDTH, 0.84, C.white, C.border);
            text(page, title, LEFT + 0.2, y + 0.09, 3.92, 0.66, {
                fontSize: 22, bold: true, color: C.blue,
            });
            text(page, detail, LEFT + 4.31, y + 0.09, 7.54, 0.66, {fontSize: 19});
        });
        rectangle(page, LEFT, 5.61, WIDTH, 0.69, C.dark);
        text(page, 'aiq-magnet-evals show BUNDLE', LEFT + 0.2, 5.7, WIDTH - 0.4, 0.51, {
            fontFace: MONO, fontSize: 19, color: C.light,
        });
        notes(page,
            'Bundle verification and metric reads are engine-free. The same bundle can report execution success and partial coverage. A reviewer or MAGNET policy judges the coverage and metric selection appropriate for the claim.',
            'docs/api.md#run-bundle-manifest-schema-1', 'docs/adrs/0004-run-artifacts-and-status.md',
            'magnet_evals/outputs.py');
    }

    {
        const page = slide('Adapter maintainers connect an engine', 'Start with a native evaluation and a captured output you can check.');
        card(page, LEFT, 2.35, 5.9, 3.04, 'Map the request',
            'Validate declared inputs, resolve the native task and model setup, then use the engine’s own execution and scoring.');
        card(page, LEFT + 6.19, 2.35, 5.9, 3.04, 'Hand off verified support',
            'Preserve native files and test the normalized records against a pinned native fixture.', C.teal);
        band(page, 'Start at the adapter contract and the native conformance suite.');
        notes(page,
            'Adapter authors own the native mapping and evidence for supported combinations. Core imports and bundle reads must work without loading the engine. Use the engine-free fixture regressions to check normalization and the native suite to verify the runtime path.',
            'magnet_evals/backends/base.py', 'tests/native/test_conformance.py',
            'docs/adrs/0005-backend-contract-and-workers.md', 'docs/release-gate.md');
    }

    {
        const page = slide('Pick your starting point', 'Use the entry point that answers the question you have today.');
        const entries = [
            ['I need one result', 'README quickstart', '#quickstart'],
            ['I need to schedule evaluations', 'MAGNET integration guide', '/blob/main/docs/planning/aiq-magnet-integration-plan.md'],
            ['I need to review a run', 'Bundle reference', '/blob/main/docs/api.md#run-bundle-manifest-schema-1'],
            ['I need to extend engine support', 'Architecture and code map', '/blob/main/docs/planning/architecture.md#code-map'],
        ];
        entries.forEach(([need, label, url], i) => {
            const y = 2.22 + i * 1.02;
            rectangle(page, LEFT, y, WIDTH, 0.87, C.white, C.border);
            text(page, need, LEFT + 0.2, y + 0.1, 6.54, 0.67, {fontSize: 22, bold: true});
            text(page, label, LEFT + 6.96, y + 0.1, 4.9, 0.67, {
                fontSize: 19, color: C.blue, hyperlink: {url: REPO + url},
            });
        });
        notes(page,
            'For a mixed audience, suggest that the researcher and reviewer try the quickstart together. The researcher learns how to obtain the bundle and the reviewer gets a known result to inspect. Use the architecture map when the task is to change the software.',
            'README.md#quickstart', 'docs/planning/aiq-magnet-integration-plan.md',
            'docs/api.md#run-bundle-manifest-schema-1', 'docs/planning/architecture.md#code-map');
    }

    await write();
};
