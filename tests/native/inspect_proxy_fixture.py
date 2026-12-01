"""Inspect task for the scripted proxy's tool and context-stop responses."""

from inspect_ai import Task, task
from inspect_ai.agent import react
from inspect_ai.dataset import Sample
from inspect_ai.scorer import match

from tests.native.inspect_fixture import double


@task
def proxy_context_task():
    return Task(
        dataset=[Sample(input="Use double on two.", target="4")],
        solver=react(tools=[double()]),
        scorer=match(),
    )
