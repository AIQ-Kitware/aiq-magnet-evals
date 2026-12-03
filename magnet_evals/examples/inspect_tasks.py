"""Deterministic Inspect example tasks and the local ``aiq_example`` provider.

Use as ``"task": "python:magnet_evals.examples.inspect_tasks:generation"`` with
``"engine_options": {"registration_modules": ["magnet_evals.examples.inspect_tasks"]}``
and a primary model ``{"model": "local", "provider": "aiq_example"}``.
"""

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.model import (
    ChatMessage,
    GenerateConfig,
    ModelAPI,
    ModelOutput,
    modelapi,
)
from inspect_ai.scorer import includes, match
from inspect_ai.solver import generate, use_tools
from inspect_ai.tool import Tool, ToolChoice, ToolInfo, tool
from inspect_ai.util import (
    ComposeConfig,
    ComposeService,
    SandboxEnvironmentSpec,
    sandbox,
)

#: The Docker sandbox image, pinned by digest. It is defined in this module's
#: source, so the measurement identity (which hashes the task source) changes
#: whenever the sandbox image does.
DOCKER_SANDBOX_IMAGE = "ubuntu:24.04@sha256:008173c23f95b170204355c12626cb5a965d779a7e1283b09e9cffbb1bf33ca3"


@modelapi(name="aiq_example")
class ExampleModel(ModelAPI):
    """Calls the first offered tool once with ``value=2``, then answers "4"."""

    async def generate(
        self,
        input: list[ChatMessage],
        tools: list[ToolInfo],
        tool_choice: ToolChoice,
        config: GenerateConfig,
    ) -> ModelOutput:
        del tool_choice, config
        if tools and not any(message.role == "tool" for message in input):
            return ModelOutput.for_tool_call(
                model=self.model_name,
                tool_name=tools[0].name,
                tool_arguments={"value": 2},
            )
        return ModelOutput.from_content(model=self.model_name, content="4")


@tool
def aiq_example_double() -> Tool:
    async def execute(value: int) -> str:
        """Double an integer value.

        Args:
            value: Value supplied by the model to the doubling tool.

        Returns:
            The doubled value rendered for the model.
        """
        return str(value * 2)

    return execute


@tool
def aiq_example_sandbox_double() -> Tool:
    async def execute(value: int) -> str:
        """Double an integer inside the sandbox.

        Args:
            value: Value the sandboxed tool should double.

        Returns:
            The sandbox process's output containing the doubled value.
        """
        result = await sandbox().exec(["sh", "-c", f"echo $(({int(value)} * 2))"])
        return result.stdout.strip()

    return execute


@task
def generation() -> Task:
    """Scored generation with two native scorers.

    Returns:
        An Inspect task with a deterministic dataset and matching and containment
        scorers.
    """
    return Task(
        dataset=[Sample(input="Two plus two?", target="4")],
        solver=generate(),
        scorer=[match(), includes()],
    )


@task
def tool_task() -> Task:
    """A multi-turn solver that really calls a tool before answering.

    Returns:
        An Inspect task that requires a native tool call before scoring the answer.
    """
    return Task(
        dataset=[Sample(input="Use aiq_example_double on two.", target="4")],
        solver=[use_tools(aiq_example_double()), generate()],
        scorer=match(),
    )


@task
def sandbox_task() -> Task:
    """A tool that executes inside Inspect's ``local`` sandbox.

    Returns:
        An Inspect task that runs the doubling tool in a local sandbox before scoring.
    """
    return Task(
        dataset=[Sample(input="Use aiq_example_sandbox_double on two.", target="4")],
        solver=[use_tools(aiq_example_sandbox_double()), generate()],
        scorer=match(),
        sandbox="local",
    )


@task
def docker_sandbox_task() -> Task:
    """The same tool, executing inside a Docker container (opt-in; needs Docker).

    The container has no network and no host mounts; Inspect creates it for
    the sample and removes it afterwards.

    Returns:
        An Inspect task configured to run the doubling tool in an isolated Docker
        sandbox.
    """
    compose = ComposeConfig(
        services={
            "default": ComposeService(
                image=DOCKER_SANDBOX_IMAGE,
                command="tail -f /dev/null",
                init=True,
                network_mode="none",
                stop_grace_period="1s",
            )
        }
    )
    return Task(
        dataset=[Sample(input="Use aiq_example_sandbox_double on two.", target="4")],
        solver=[use_tools(aiq_example_sandbox_double()), generate()],
        scorer=match(),
        sandbox=SandboxEnvironmentSpec(type="docker", config=compose),
    )
