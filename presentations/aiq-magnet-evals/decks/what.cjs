const {makeDeck, C, MONO, REPO, LEFT, WIDTH} = require('../layout.cjs');
const exampleRequest = require('../../../examples/inspect_generation_request.json');

module.exports = async function buildWhat() {
    const {text, rectangle, arrow, slide, card, band, notes, cover, write} = makeDeck({
        title: 'What is aiq-magnet-evals?',
        subject: 'An introduction to native evaluation and reusable run bundles',
        filename: 'aiq-magnet-evals-intro.pptx',
    });

    // Introduce the package before introducing the engine or scheduler details.
    {
        const page = cover(
            'What is aiq-magnet-evals?',
            'Run evaluations across native engines and keep results you can inspect and reuse.',
        );
        const stages = [
            ['Request', 'Task, model, and settings'],
            ['Get a result', 'Reuse, execution, or import'],
            ['Run bundle', 'Metrics and native artifacts'],
        ];
        stages.forEach(([title, detail], i) => {
            const x = LEFT + i * 4.14;
            rectangle(page, x, 4.63, 3.79, 1.36, C.darkPanel);
            text(page, title, x + 0.2, 4.77, 3.39, 0.42, {fontSize: 22, bold: true, color: C.cyan});
            text(page, detail, x + 0.2, 5.25, 3.39, 0.4, {fontSize: 17, color: C.light});
            if (i < stages.length - 1) arrow(page, x + 3.82, x + 4.1, 5.31, C.cyan);
        });
        notes(page,
            'Start with one evaluation of a specified task and model. The package gives the caller a consistent way to obtain its result and a common bundle to open later. Inspect, OLMo Eval, HELM, and Harbor adapters preserve the native behavior of supported combinations.',
            'README.md', 'docs/planning/architecture.md', 'docs/planning/phase1-capabilities.md');
    }

    {
        const page = slide('Why use a shared evaluation layer?', 'The same questions come up across engines.');
        const rows = [
            ['Which inputs did this run use?', 'Record the resolved task, model, engine, and settings.'],
            ['Can I use a result I already have?', 'Check measurement identity and bundle integrity before reuse.'],
            ['What happened on individual samples?', 'Read normalized records and follow their native artifacts.'],
        ];
        rows.forEach(([question, answer], i) => {
            const y = 2.25 + i * 1.13;
            rectangle(page, LEFT, y, WIDTH, 0.96, C.white, C.border);
            text(page, question, LEFT + 0.21, y + 0.09, 5.19, 0.78, {
                fontSize: 21, bold: true, color: C.blue,
            });
            text(page, answer, LEFT + 5.61, y + 0.09, 6.25, 0.78, {fontSize: 19});
        });
        band(page, 'A common run bundle gives each reader the same place to start.');
        notes(page,
            'Native frameworks have their own environments, output formats, and coverage conventions. The shared interface gives readers consistent entry points and preserves the underlying native evidence. Reuse requires known measurement provenance and a validated successful stored result.',
            'docs/adrs/0001-package-boundary.md', 'docs/adrs/0003-identity-model.md',
            'docs/adrs/0004-run-artifacts-and-status.md');
    }

    {
        const page = slide('Who uses it?', 'Start with the role you play in the evaluation.');
        card(page, LEFT, 2.36, 3.79, 2.94, 'Researchers',
            'Run a specified task and model. Revisit metrics and samples from the saved bundle.');
        card(page, LEFT + 4.14, 2.36, 3.79, 2.94, 'Pipeline maintainers',
            'Call the evaluator from MAGNET and kwdagger jobs and reuse validated results.', C.teal);
        card(page, LEFT + 8.28, 2.36, 3.79, 2.94, 'Engine integrators',
            'Map requests to a native runtime and preserve its scores, coverage, and artifacts.');
        notes(page,
            'Researchers can work through the CLI or Python. Pipeline maintainers build evaluation jobs and apply their own evidence rules. An adapter author owns the mapping into native task, solver, model, and output formats for one engine.',
            'README.md', 'docs/api.md', 'docs/adrs/0005-backend-contract-and-workers.md',
            'docs/adrs/0006-scheduler-and-magnet-boundary.md');
    }

    {
        const page = slide('Where it fits', 'A scheduled job calls the evaluator when it runs.');
        const layers = [
            ['MAGNET + kwdagger', 'Compile the job from its declared inputs.', C.blue, C.white],
            ['aiq-magnet-evals', 'Resolve the request and obtain a run bundle.', C.teal, C.tealLight],
            ['Native engine', 'Run the task and score its outputs.', C.blue, C.white],
        ];
        layers.forEach(([title, body, accent, fill], i) => {
            const x = LEFT + i * 4.14;
            card(page, x, 2.34, 3.79, 2.33, title, body, accent, fill);
            if (i < layers.length - 1) arrow(page, x + 3.82, x + 4.1, 3.45);
        });
        text(page, 'Adapters include Inspect, OLMo Eval, HELM, and Harbor.', LEFT, 4.95, WIDTH, 0.4,
            {fontSize: 19, color: C.muted});
        text(page, 'Model-backed jobs can use an endpoint managed by infer-stack.', LEFT, 5.37, WIDTH, 0.4,
            {fontSize: 19, color: C.muted});
        band(page, 'MAGNET reads the bundle and selects evidence for the claim.');
        notes(page,
            'The planner may have no native engine, model endpoint, or worker interpreter available. The generated command observes that environment at execution time. Native engines may call inference endpoints, including endpoints managed by infer-stack. Standalone users can call the same evaluator directly.',
            'docs/planning/architecture.md', 'docs/adrs/0013-offline-command-planning.md',
            'docs/adrs/0006-scheduler-and-magnet-boundary.md');
    }

    {
        const page = slide(
            'How the worker resolves a request',
            'The request describes the measurement. The job supplies the runtime.',
        );
        const model = exampleRequest.models.find(binding => binding.role === 'primary');
        const fields = [
            ['Engine', exampleRequest.engine],
            ['Task factory', exampleRequest.task.split(':').at(-1)],
            ['Data revision', exampleRequest.data_revision],
            ['Primary model', `${model.provider}/${model.model}`],
            ['Model revision', model.revision],
        ];
        rectangle(page, LEFT, 2.23, 5.05, 3.5, C.dark);
        text(page, 'Inspect example request', LEFT + 0.22, 2.44, 4.61, 0.43, {
            fontSize: 21, bold: true, color: C.cyan,
        });
        fields.forEach(([label, value], i) => {
            const y = 3.04 + i * 0.45;
            text(page, label, LEFT + 0.22, y, 1.56, 0.31, {fontSize: 15, color: C.light});
            text(page, value, LEFT + 1.83, y, 3, 0.31, {
                fontFace: MONO, fontSize: 15, color: C.white,
            });
        });
        arrow(page, 5.76, 6.22, 3.98);
        const steps = [
            ['Start the native worker', 'The job uses --worker-python to select the Inspect environment.'],
            ['Build native settings', 'The adapter loads the task factory and binds the model, generation, and engine options.'],
            ['Identify the measurement', 'The resolved settings, revisions, and source digests form the store key.'],
        ];
        steps.forEach(([title, detail], i) => {
            const y = 2.23 + i * 1.19;
            rectangle(page, 6.31, y, 6.4, 1.11, C.white, C.border);
            text(page, title, 6.51, y + 0.1, 6, 0.31, {
                fontSize: 19, bold: true, color: C.blue,
            });
            text(page, detail, 6.51, y + 0.44, 6, 0.56, {
                fontSize: 16, valign: 'top',
            });
        });
        band(page, 'A new model revision changes the store key. An endpoint URL change alone keeps it.');
        notes(page,
            'The left-hand panel shows selected fields from the runnable quickstart request. Its task reference is python:magnet_evals.examples.inspect_tasks:generation. The worker imports that module and its registrations, resolves the model to aiq_example/local, and uses a digest of the task source for task identity. The measurement also includes the engine version, adapter source, and native configuration. The job supplies the worker interpreter, endpoint addresses, and credentials as operational settings. If an endpoint starts serving different weights, update the model revision or cache token. Unknown identity inputs prevent reuse.',
            'examples/inspect_generation_request.json', 'magnet_evals/backends/inspect_ai/adapter.py',
            'magnet_evals/identity.py', 'magnet_evals/runner.py', 'docs/planning/architecture.md#identities');
    }

    {
        const page = slide('When can the store reuse a result?', 'A hit returns the existing bundle. A miss follows the requested operation.');
        const columns = [
            [LEFT, 3.34, 'Requested operation'],
            [LEFT + 3.47, 4.34, 'Look for a validated result'],
            [LEFT + 7.94, 4.15, 'On a miss'],
        ];
        columns.forEach(([x, w, label]) => text(page, label, x + 0.17, 2.23, w - 0.34, 0.47, {
            fontSize: 17, bold: true, color: C.muted,
        }));
        const rows = [
            ['Execute or reuse', 'Same resolved measurement', 'Execute the engine'],
            ['Explicit native import', 'Same measurement and native content', 'Snapshot and normalize the source'],
        ];
        rows.forEach((row, i) => {
            const y = 2.88 + i * 1.25;
            columns.forEach(([x, w], j) => {
                rectangle(page, x, y, w, 1.05, j === 0 ? C.blueLight : C.white, C.border);
                text(page, row[j], x + 0.17, y + 0.09, w - 0.34, 0.87, {
                    fontSize: 20, bold: j === 0, color: j === 0 ? C.blue : C.ink,
                });
            });
        });
        band(page, 'The store gives executed results and imports separate reuse slots.');
        notes(page,
            'Use plain ensure for execute-or-reuse. Supply an import source when importing and reusing specific native bytes. Reusable acquisitions recheck their slot under a store lock. If provenance is insufficient, the evaluator makes a fresh attempt for the requested operation. Native resolution happens before checking reuse, so a hit avoids another execution of the measurement.',
            'docs/adrs/0011-single-flight-and-content-keyed-imports.md',
            'docs/adrs/0012-imports-are-not-executions.md', 'docs/api.md');
    }

    {
        const page = slide('What comes back in the bundle?', 'Readers can verify and inspect it without the engine installed.');
        const entries = [
            ['resolved_request.json', 'Resolved configuration and measurement identity'],
            ['results.json', 'Metrics, samples, coverage, and diagnostics'],
            ['native/ + run_manifest.json', 'Original artifacts, their inventory, and checksums'],
        ];
        entries.forEach(([filename, detail], i) => {
            const y = 2.31 + i * 1.11;
            rectangle(page, LEFT, y, WIDTH, 0.93, C.white, C.border);
            text(page, filename, LEFT + 0.2, y + 0.08, 5.39, 0.77, {
                fontFace: MONO, fontSize: 19, bold: true, color: C.blue,
            });
            text(page, detail, LEFT + 5.8, y + 0.08, 6.12, 0.77, {fontSize: 19});
        });
        band(page, 'Execution status and sample coverage are separate facts.');
        notes(page,
            'The list highlights the files a new reader will usually open. attempt.json records diagnostics, the operational context, and promotion lineage where applicable. ATTEMPT_TERMINAL marks publication and RUN_COMPLETE marks success. A succeeded result can have partial or unknown coverage. MAGNET decides whether that result supports a claim.',
            'docs/api.md#run-bundle-manifest-schema-1', 'docs/adrs/0004-run-artifacts-and-status.md',
            'magnet_evals/outputs.py');
    }

    {
        const page = slide('One bundle can answer several questions', 'Read the scores that the engine already computed.');
        card(page, LEFT, 2.37, 5.1, 3.24, 'Saved evaluation',
            'One Inspect task ran both scorers and saved both metric records.', C.teal, C.tealLight);
        const scorers = [
            ['Match scorer', 'Match the target at the end.'],
            ['Includes scorer', 'Find the target anywhere in the response.'],
        ];
        scorers.forEach(([title, body], i) => {
            const y = 2.29 + i * 1.68;
            rectangle(page, 6.74, y, 5.97, 1.4, C.white, C.border);
            text(page, title, 6.95, y + 0.14, 5.54, 0.43, {fontSize: 23, bold: true, color: C.blue});
            text(page, body, 6.95, y + 0.69, 5.54, 0.43, {fontSize: 19});
            arrow(page, 5.77, 6.69, y + 0.72);
        });
        band(page, 'A different metric selection can read the same saved evaluation.');
        notes(page,
            'The deterministic Inspect example configures match and includes scorers together. Each accuracy can be selected from the saved records by scorer and metric. Changing which stored scorer a reader uses changes the evidence view. Asking the native engine to compute a different scorer changes the measurement.',
            'magnet_evals/examples/inspect_tasks.py', 'examples/inspect_generation_request.json',
            'docs/adrs/0003-identity-model.md', 'magnet_evals/outputs.py');
    }

    {
        const page = slide('Try one evaluation', 'The README quickstart uses a deterministic local Inspect example.');
        rectangle(page, LEFT, 2.3, WIDTH, 1.38, C.dark);
        text(page, 'store=$(mktemp -d)\naiq-magnet-evals ensure examples/inspect_generation_request.json \\\n    --store "$store" --worker-python .venv-inspect/bin/python',
            LEFT + 0.25, 2.52, WIDTH - 0.5, 0.94, {
                fontFace: MONO, fontSize: 17, color: C.light, valign: 'top',
            });
        card(page, LEFT, 4.02, 5.9, 1.92, 'First call', 'The engine executes and saves a bundle.');
        card(page, LEFT + 6.19, 4.02, 5.9, 1.92, 'Second call', 'The store returns the same bundle.', C.teal);
        text(page, 'Open the README quickstart', LEFT, 6.28, WIDTH, 0.39, {
            fontSize: 19, bold: true, color: C.blue, hyperlink: {url: REPO + '#quickstart'},
        });
        notes(page,
            'Activate the CLI environment from the README quickstart and point --worker-python at the pinned Inspect environment. The first call reports executed. The second reports reused and returns the same path. Use aiq-magnet-evals show on that path to see records or read results through load_run in Python. This fixture needs no GPU, Docker, or API key.',
            'README.md#quickstart', 'examples/inspect_generation_request.json', 'docs/api.md');
    }

    await write();
};
