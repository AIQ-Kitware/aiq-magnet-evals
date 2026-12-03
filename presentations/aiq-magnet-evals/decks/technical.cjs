const {makeDeck, C, MONO, REPO, LEFT, WIDTH} = require('../layout.cjs');
const Prism = require('prismjs');
require('prismjs/components/prism-bash');
require('prismjs/components/prism-json');
require('prismjs/components/prism-yaml');

const MAGNET_SOURCE = 'https://github.com/Erotemic/aiq-magnet/blob/f33597bea21323122017f1eefba44add366042ae';
const MAGNET_EXAMPLE = MAGNET_SOURCE + '/magnet/examples/magnet_evals';
const EEE_HARBOR = 'https://github.com/evaleval/every_eval_ever/pull/374';

const SYNTAX_COLORS = {
    'assign-left': 'FFC1AA',
    boolean: 'FFD68F',
    command: C.cyan,
    function: C.cyan,
    key: '9EDBFF',
    number: 'FFD68F',
    operator: 'A8C1CE',
    parameter: 'FFD68F',
    property: '9EDBFF',
    punctuation: 'A8C1CE',
    scalar: 'BAE9BF',
    string: 'BAE9BF',
    variable: 'FFC1AA',
};

Prism.languages.insertBefore('bash', 'function', {
    command: {
        pattern: /(^[ \t]*)(?:aiq-magnet-evals|magnet)(?=[ \t])/m,
        lookbehind: true,
    },
});

function syntaxRuns(tokens, color = C.light) {
    return tokens.flatMap(token => {
        if (typeof token === 'string') {
            return {text: token, options: {color}};
        }
        return syntaxRuns([].concat(token.content), SYNTAX_COLORS[token.type] ?? color);
    });
}

function highlightedCode(source, language) {
    const tokens = Prism.tokenize(source, Prism.languages[language]);
    // Give PowerPoint explicit breaks so a multiline token cannot split a
    // line before the next token has been added to it.
    return syntaxRuns(tokens).flatMap(({text, options}) =>
        text.split('\n').flatMap((line, i, lines) => {
            const breakLine = i < lines.length - 1;
            return line || breakLine ? [{text: line, options: {...options, breakLine}}] : [];
        })
    );
}

module.exports = async function buildTechnical() {
    const {text, rectangle, arrow, slide, card, band, notes, cover, coverBand, write} = makeDeck({
        title: 'MAGNET benchmark execution',
        subject: 'aiq-magnet-evals technical overview',
        filename: 'aiq-magnet-evals-technical-overview.pptx',
    });

    function code(page, lines, x, y, w, h, fontSize = 16, language = null) {
        rectangle(page, x, y, w, h, C.dark);
        const source = lines.join('\n');
        const content = language ? highlightedCode(source, language) : source;
        text(page, content, x + 0.22, y + 0.16, w - 0.44, h - 0.32, {
            fontFace: MONO, fontSize, color: C.light, valign: 'top',
        });
    }

    function rows(page, entries, {y = 2.29, step = 1.03, labelWidth = 3.52, mono = false} = {}) {
        entries.forEach(([label, detail], i) => {
            const top = y + i * step;
            rectangle(page, LEFT, top, WIDTH, step - 0.12, C.white, C.border);
            text(page, label, LEFT + 0.2, top + 0.08, labelWidth - 0.34, step - 0.28, {
                fontSize: mono ? 16 : 20, fontFace: mono ? MONO : 'Liberation Sans',
                bold: true, color: C.blue,
            });
            text(page, detail, LEFT + labelWidth + 0.15, top + 0.08, WIDTH - labelWidth - 0.36,
                step - 0.28, {fontSize: 18});
        });
    }

    {
        const page = cover(
            'MAGNET benchmark execution',
            'A technical overview of aiq-magnet-evals, from the benchmark request to the files it writes.',
        );
        coverBand(page, 'Choose a task and a model. Run the engine. Read the result.');
        notes(page,
            'Follow one runnable Inspect fixture through the MAGNET recipe and the standalone CLI. The package obtains one evaluation at a time. MAGNET schedules evaluations and decides which scores can be used as evidence.',
            'README.md#quickstart', 'docs/planning/architecture.md');
    }

    {
        const page = slide('Inspect example inputs and results', 'The shipped Inspect example exercises the full path with a single sample.');
        code(page, ['Prompt    Two plus two?', 'Target   4', 'Reply    4'], LEFT, 2.47, 5.21, 2.2, 22);
        rows(page, [
            ['match', 'accuracy = 1.0'],
            ['includes', 'accuracy = 1.0'],
        ], {y: 4.94, step: 0.75, labelWidth: 3.3, mono: true});
        arrow(page, 5.98, 6.66, 3.55);
        card(page, 6.84, 2.47, 5.87, 2.2, 'Inspect scores the reply',
            'The evaluator saves both scores and keeps the .eval log.', C.teal, C.tealLight);
        notes(page,
            'These are the observed accuracy values from the pinned Inspect worker. The provider is deterministic and the dataset is a one-row fixture. Use it to demonstrate the software, with a real benchmark and model for a scientific result. Inspect also returned a stderr metric for each scorer. The two accuracy values are separate records in results.json.',
            'examples/inspect_generation_request.json', 'magnet_evals/examples/inspect_tasks.py',
            'docs/api.md#run-bundle-manifest-schema-1');
    }

    {
        const page = slide('Responsibilities', 'From a MAGNET recipe to the evidence used in a claim.');
        rows(page, [
            ['MAGNET', 'EvaluationNode turns recipe inputs into a request. MAGNET selects the eligible score for the claim.'],
            ['kwdagger', 'Builds the dependency graph, schedules commands, and skips completed nodes using their declared outputs.'],
            ['magnet_evals', 'Resolves the request, obtains a result by reuse, execution, or import, and writes the run bundle.'],
            ['Benchmark engine', 'Loads the task data, runs the solver, scores its outputs, and writes native logs.'],
            ['infer-stack (optional)', 'Serves the model when the recipe requests a lease. The engine calls the model endpoint.'],
        ], {step: 0.88});
        notes(page,
            'Trace one recipe through the five responsibilities. MAGNET owns EvaluationNode and claim readout. kwdagger builds the command from declared inputs and delegates execution to the queue. The evaluator calls the native engine in its worker environment as needed and saves common JSON with original native artifacts. The engine owns benchmark behavior and grading. A compatible engine can call an existing endpoint, or MAGNET can lease one through infer-stack.',
            'docs/planning/architecture.md', 'docs/adrs/0013-offline-command-planning.md',
            MAGNET_SOURCE + '/magnet/backends/magnet_evals/pipeline.py', MAGNET_EXAMPLE + '/README.md');
    }

    {
        const page = slide('MAGNET EvaluationNode configuration', 'This example configures the evaluator node for Inspect scored generation.');
        code(page, [
            'evaluate:',
            '  class: magnet.backends.magnet_evals.EvaluationNode',
            '  algo_params:',
            '    engine: inspect_ai',
            '    task: >-',
            '      python:magnet_evals.examples.inspect_tasks:generation',
            '    data_revision: example-v1',
            '    models:',
            '    - role: primary',
            '      provider: aiq_example',
            '      model: local',
            '      revision: local-v1',
        ], LEFT, 2.28, 7.56, 3.5, 14, 'yaml');
        text(page, 'Task and data', 8.48, 2.39, 4.17, 0.38, {fontSize: 22, bold: true, color: C.blue});
        text(page, 'Choose an engine-specific task. Pin the task, data, and model versions for reuse.',
            8.48, 2.91, 4.13, 1.07, {fontSize: 18, valign: 'top'});
        text(page, 'Worker and endpoint', 8.48, 4.11, 4.17, 0.38, {fontSize: 22, bold: true, color: C.blue});
        text(page, 'Choose the engine’s Python and supply any model URL and credentials at runtime.',
            8.48, 4.63, 4.13, 1.1, {fontSize: 18, valign: 'top'});
        band(page, 'The engine runs and scores the task. The model provider supplies its answers.');
        notes(page,
            'The evaluate node under kwdagger.pipeline.nodes uses the general MAGNET EvaluationNode class. The chosen engine and task determine whether it runs scored generation or an agentic benchmark. This excerpt omits registration_modules, select, and perf_params. Use the linked recipe for the complete example. Reuse needs a task revision or a source digest, a data revision, a model revision or cache token for every role, and known engine provenance. The worker interpreter and credentials are operational settings.',
            'docs/api.md#request-schema-1', 'examples/inspect_generation_request.json',
            MAGNET_EXAMPLE + '/inspect_generation.yaml');
    }

    {
        const page = slide('Dataset sources by task', 'The worker must be able to read whatever data the task uses.');
        rows(page, [
            ['Built-in benchmark', 'The SWE-bench Verified task asks Inspect-Evals for the pinned dataset and selects the requested instances.'],
            ['Your own data', 'An Inspect Python task can load your CSV or JSON, define scoring, and accept a path through task_options.'],
            ['Local Harbor tasks', 'Point Harbor at a directory of tasks. Each task includes its environment, instructions, and verifier.'],
        ], {step: 1.14});
        band(page, 'For a changed dataset, update data_revision so reuse distinguishes it.');
        notes(page,
            'There is no universal dataset fetcher in the evaluator. A native task can fetch and cache its own data. The Harbor adapter accepts a local path: reference and requires task.toml directories. For Inspect, the request can name an importable Python factory or a native task reference. task_options are passed as task_args. The quickstart uses a dataset declared in its task factory.',
            'magnet_evals/benchmarks/inspect_verified_task.py', 'magnet_evals/backends/inspect_ai/adapter.py',
            'examples/harbor_synthetic_request.json', 'docs/api.md#request-schema-1');
    }

    {
        const page = slide('MAGNET CLI execution', 'Run this from the MAGNET checkout with an Inspect worker available.');
        code(page, [
            'magnet evaluate_new magnet/examples/magnet_evals/inspect_generation.yaml \\',
            '    --backend tmux --output_path ./eval-demo \\',
            "    --params='matrix: {evaluate.worker_python: /path/to/inspect/bin/python}'",
        ], LEFT, 2.35, WIDTH, 1.6, 16, 'bash');
        card(page, LEFT, 4.22, 5.9, 1.95, 'Engine environment',
            'For this recipe, install Inspect 0.3.272 in the worker.');
        card(page, LEFT + 6.19, 4.22, 5.9, 1.95, 'Model serving',
            'For a leased model, set perf_params.endpoint to the infer-stack alias.', C.teal);
        text(page, 'MAGNET example recipes', LEFT, 6.48, WIDTH, 0.31, {
            fontSize: 17, bold: true, color: C.blue, hyperlink: {url: MAGNET_EXAMPLE + '/README.md'},
        });
        notes(page,
            'Install MAGNET and aiq-magnet-evals in the caller environment. Substitute the absolute path to the Inspect worker interpreter. The shipped recipe uses an in-process deterministic model in Inspect, so the demo has no endpoint requirement. For a compatible served model use its provider options for an existing URL, or let MAGNET acquire an infer-stack lease. Bind the request to the name and revision of the model being served.',
            MAGNET_EXAMPLE + '/README.md', 'README.md#quickstart',
            'docs/planning/phase1-capabilities.md');
    }

    {
        const page = slide('Idempotency and result reuse', 'For a reusable measurement, repeated ensure calls return the same saved bundle.');
        code(page, ['store=$(mktemp -d)'], LEFT, 2.27, WIDTH, 0.57, 16, 'bash');
        text(page, 'Run this command twice with the same store', LEFT, 3.02, WIDTH, 0.34, {
            fontSize: 19, bold: true, color: C.blue,
        });
        code(page, [
            'aiq-magnet-evals ensure examples/inspect_generation_request.json \\',
            '    --store "$store" --worker-python .venv-inspect/bin/python',
        ], LEFT, 3.47, WIDTH, 1.22, 16, 'bash');
        rows(page, [
            ['First call', 'action = executed, status = succeeded'],
            ['Second call', 'action = reused, same path under runs/'],
        ], {y: 4.95, step: 0.72, labelWidth: 3.05});
        text(page, 'Use the README quickstart to install and activate the CLI.', LEFT, 6.51, WIDTH, 0.32, {
            fontSize: 17, color: C.blue, hyperlink: {url: REPO + '#quickstart'},
        });
        notes(page,
            'The executed/reused pair was observed on a fresh store with Inspect 0.3.272. Keep the value of store for the second invocation. ensure prints JSON with action, status, path and reuse reasoning. python -m magnet_evals invokes the same CLI. For a one-off execution use run REQUEST --output DIR. For existing native artifacts use import-native REQUEST SOURCE --output DIR. ensure with --import-source reuses imports by request and source content.',
            'README.md#quickstart', 'docs/api.md#cli-aiq-magnet-evals-alias-aiq-evals',
            'magnet_evals/cli/evaluation_cli.py');
    }

    {
        const page = slide('Evaluation execution lifecycle', 'A MAGNET EvaluationNode and the standalone CLI both call the evaluator.');
        const stages = [
            ['Resolve', 'The worker loads the task and identifies the exact evaluation.'],
            ['Get the run', 'Reuse a matching bundle, execute and score, or import native files.'],
            ['Publish', 'Save metrics, samples, coverage, and the engine files together.'],
        ];
        stages.forEach(([title, detail], i) => {
            const x = LEFT + i * 4.14;
            card(page, x, 2.31, 3.79, 2.69, title, detail, i === 1 ? C.teal : C.blue,
                i === 1 ? C.tealLight : C.white);
            if (i < 2) arrow(page, x + 3.83, x + 4.1, 3.62);
        });
        text(page, 'MAGNET plans commands from declared inputs. The running job resolves native settings.',
            LEFT, 5.38, WIDTH, 0.49, {fontSize: 19});
        band(page, 'Read the saved bundle in Python or with show without installing the engine.');
        notes(page,
            'Resolution identifies the measurement before the evaluator checks its result store. Execution delegates sampling and scoring to the engine. The import path snapshots the native artifacts and uses their content in the store key. The evaluator publishes the bundle and keeps a failed attempt inspectable. In MAGNET, kwdagger may skip a completed node before the evaluator runs at all.',
            'docs/planning/architecture.md', 'docs/adrs/0013-offline-command-planning.md',
            'docs/adrs/0011-single-flight-and-content-keyed-imports.md');
    }

    {
        const page = slide('Result paths and store layout', 'The saved path points to a directory containing the full evaluation.');
        rows(page, [
            ['MAGNET', 'Open evaluation.json in the node output. Follow run_path to the saved bundle.'],
            ['Standalone ensure', 'Follow path in the command’s JSON output. The --store argument sets the root.'],
            ['run / import-native', 'Open the --output directory. Both commands print the bundle path.'],
        ], {step: 0.79});
        code(page, [
            'eval-demo/_kwdagger/evaluate/<node-id>/evaluation.json',
            'eval-demo/_kwdagger/_aiq_evals_store/',
            '  runs/<prefix>/<measurement>/                reusable execution',
            '  imports/<prefix>/<measurement>/<content>/  reusable native import',
            '  attempts/…                                  retained attempts',
        ], LEFT, 4.92, WIDTH, 1.66, 14);
        notes(page,
            'The node writes evaluation.json in its kwdagger output for a successful native result. Its store defaults to _aiq_evals_store under the kwdagger root and can be set by perf_params.store_dpath. An execution that publishes a failed result records attempt_summary.json in the node and preserves the bundle in attempts/. Successful non-reusable executions also return the attempt path. The store segregates unkeyed attempts. The two reusable store prefixes have different identity contracts.',
            'docs/api.md#result-store-layout', 'magnet_evals/store.py',
            MAGNET_SOURCE + '/magnet/backends/magnet_evals/pipeline.py');
    }

    {
        const page = slide('Run bundle files and formats', 'Use the JSON for routine readout. Open the native files for engine-specific detail.');
        rows(page, [
            ['resolved_request.json', 'Resolved configuration and measurement identity.'],
            ['results.json', 'EvaluationResult with metrics, sample records, coverage, status, and diagnostics.'],
            ['run_manifest.json', 'Inventory, checksums, artifact identities, and reuse flag.'],
            ['attempt.json', 'Attempt status, runtime metadata, and producing attempt when applicable.'],
            ['native/', 'Engine output such as Inspect .eval, OLMo JSONL, HELM stats JSON, or Harbor trial files.'],
        ], {step: 0.83, labelWidth: 4.1, mono: true});
        notes(page,
            'Every published terminal bundle has ATTEMPT_TERMINAL. RUN_COMPLETE marks a succeeded result. Native sources differ by engine: Inspect logs, OLMo metrics.json and optional predictions JSONL, HELM run specs and stats, or Harbor job/trial results and any saved trajectories. Native files remain authoritative for information the common representation omits. This is a package-specific schema with a version on the result and manifest.',
            'docs/api.md#run-bundle-manifest-schema-1', 'magnet_evals/contracts.py',
            'magnet_evals/artifacts.py');
    }

    {
        const page = slide('Result schema, metrics, and coverage', 'The Inspect example succeeded with one saved sample and two accuracy values.');
        code(page, [
            '{',
            '  "status": "succeeded",',
            '  "records": [{',
            '    "task": "generation",',
            '    "coverage": {',
            '      "status": "complete",',
            '      "expected": 1, "saved": 1',
            '    }',
            '  }]',
            '}',
        ], LEFT, 2.27, 5.48, 3.3, 15, 'json');
        text(page, 'Coverage and result excerpt', LEFT, 5.72, 5.48, 0.3, {fontSize: 15, color: C.muted});
        const results = [
            ['accuracy / match', '1.0'],
            ['accuracy / includes', '1.0'],
        ];
        results.forEach(([label, value], i) => {
            const y = 2.28 + i * 0.93;
            rectangle(page, 6.42, y, 6.29, 0.81, C.white, C.border);
            text(page, label, 6.63, y + 0.1, 4.17, 0.59, {fontSize: 20, color: C.blue});
            text(page, value, 11.06, y + 0.08, 1.35, 0.63, {
                fontSize: 25, bold: true, color: C.teal, align: 'right',
            });
        });
        text(page, 'Metrics depend on the task. Harbor can report verifier rewards. For a failed run, check diagnostics and native logs.',
            6.42, 4.35, 6.29, 1.17, {fontSize: 18, valign: 'top'});
        band(page, 'A succeeded run can have partial or unknown sample coverage.');
        notes(page,
            'This JSON is a field subset of the observed bundle. Actual coverage also includes processed=1 and failed=0. Both accuracy metrics have a denominator of 1. The native sample’s scores use Inspect’s correctness labels. The sample records may also contain reductions, so their raw length is not a coverage count. Canceled, incomplete, and failed attempts can have partial output. Read status and coverage separately. Ensure may also report a request or runtime error before a bundle exists.',
            'magnet_evals/contracts.py', 'docs/adrs/0004-run-artifacts-and-status.md',
            'magnet_evals/cli/evaluation_cli.py');
    }

    {
        const page = slide('Metric selection in MAGNET', 'The bundle can contain several scores for the same task.');
        code(page, ['aiq-magnet-evals show BUNDLE'], LEFT, 2.29, WIDTH, 0.7, 17, 'bash');
        text(page, 'Replace BUNDLE with the run directory. In Python, use load_run and select_metrics.',
            LEFT, 3.19, WIDTH, 0.46, {fontSize: 18});
        code(page, [
            'select:',
            '  scorer: match',
            '  metric: accuracy',
        ], LEFT, 4.05, 5, 1.48, 17, 'yaml');
        arrow(page, 5.77, 6.44, 4.79);
        text(page, 'metrics.evaluate.score = 1.0', 6.65, 4.19, 6.03, 0.55, {
            fontFace: MONO, fontSize: 19, bold: true, color: C.teal,
        });
        text(page, 'MAGNET exposes a score when exactly one metric matches and the result meets its evidence policy.',
            6.65, 4.89, 6.03, 0.95, {fontSize: 18, valign: 'top'});
        band(page, 'Changing the metric selector can use the same saved evaluation.');
        notes(page,
            'show verifies and summarizes the bundle by default. It lists result records and sample count. To inspect individual samples use sample_records(load_run(path)) or read results.json. The example recipe selects match accuracy; includes accuracy is still present in the same run. MAGNET reads back the selected result from evaluation.json and the validated bundle when constructing the evidence view.',
            'magnet_evals/outputs.py', 'magnet_evals/cli/evaluation_cli.py',
            MAGNET_EXAMPLE + '/inspect_generation.yaml');
    }

    {
        const page = slide('Every Eval Ever interoperability', 'The evaluator has a built-in normalization path. EEE is a separate export format.');
        rows(page, [
            ['Used by MAGNET today', 'Adapters normalize results. MAGNET reads results.json, and reviewers can open the original files in native/.'],
            ['Earlier EEE experiments', 'ADR-0008 kept our schema after fixture conversion lost or could not represent some required fields.'],
            ['Upstream Harbor work', 'EEE PR #374 proposes Harbor conversion plus aggregate JSON, sample JSONL, and ATIF traces in JSONL.'],
        ], {step: 1.1});
        text(page, 'Open upstream PR #374 · status checked Dec 3, 2026', LEFT, 5.72, WIDTH, 0.32, {
            fontSize: 18, color: C.blue, bold: true, hyperlink: {url: EEE_HARBOR},
        });
        band(page, 'The current integration ends at the run bundle. EEE export would be separate.', 6.14);
        notes(page,
            'Earlier eval_audit work used EEE for HELM artifacts. Phase 1 evaluated EEE schema 0.3.0 on native fixtures; ADR-0008 records the decision and its limitations at that revision. Those findings do not establish the behavior of the proposed 0.4.0 schema. GitHub shows PR #374 open as of December 3, 2026. Harbor support in that PR is a converter for native job output, separate from MAGNET’s run bundle contract. We have not tested the PR against our Harbor fixtures.',
            'docs/adrs/0008-normalized-schema-fixture-decision.md', 'docs/planning/phase1-evidence.md',
            'https://github.com/evaleval/every_eval_ever', EEE_HARBOR);
    }

    await write();
};
