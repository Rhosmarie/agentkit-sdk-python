# Copyright (c) 2026 Beijing Volcano Engine Technology Co., Ltd. and/or its affiliates.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Initialize Dockerfile templates for custom sandbox images."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import typer

from agentkit.toolkit.cli.sandbox.sandbox_client import error
from agentkit.toolkit.docker.utils import create_dockerignore_file


@dataclass(frozen=True)
class DockerfileTemplate:
    name: str
    resource_path: str
    default_output: str
    description: str


_TEMPLATE_ROOT = (
    Path(__file__).resolve().parents[2] / "resources" / "templates" / "sandbox"
)

_PRIMARY_TEMPLATE_NAMES = (
    "aio",
    "skill",
    "code",
    "code-install-package",
    "code-install-skills",
    "code-web-server",
)

_AVAILABLE_TEMPLATES: dict[str, DockerfileTemplate] = {
    "aio": DockerfileTemplate(
        name="aio",
        resource_path="Dockerfile.aio-sandbox",
        default_output="Dockerfile.aio-sandbox",
        description="All-in-one sandbox image.",
    ),
    "skill": DockerfileTemplate(
        name="skill",
        resource_path="Dockerfile.skill-sandbox",
        default_output="Dockerfile.skill-sandbox",
        description="Skills sandbox image.",
    ),
    "skills": DockerfileTemplate(
        name="skills",
        resource_path="Dockerfile.skill-sandbox",
        default_output="Dockerfile.skill-sandbox",
        description="Skills sandbox image.",
    ),
    "code": DockerfileTemplate(
        name="code",
        resource_path="Dockerfile.code-sandbox.install-package",
        default_output="Dockerfile.code-sandbox",
        description="Code sandbox image with additional npm packages installed.",
    ),
    "code-install-package": DockerfileTemplate(
        name="code-install-package",
        resource_path="Dockerfile.code-sandbox.install-package",
        default_output="Dockerfile.code-sandbox.install-package",
        description="Code sandbox image with additional npm packages installed.",
    ),
    "code-install-skills": DockerfileTemplate(
        name="code-install-skills",
        resource_path="Dockerfile.code-sandbox.install-skills",
        default_output="Dockerfile.code-sandbox.install-skills",
        description="Code sandbox image with local Codex skills copied in.",
    ),
    "code-web-server": DockerfileTemplate(
        name="code-web-server",
        resource_path="Dockerfile.code-sandbox.web-server",
        default_output="Dockerfile.code-sandbox.web-server",
        description="Code sandbox image with nginx routing to a local server.",
    ),
    "package": DockerfileTemplate(
        name="package",
        resource_path="Dockerfile.code-sandbox.install-package",
        default_output="Dockerfile.install-package",
        description="Legacy alias for code-install-package.",
    ),
    "web-server": DockerfileTemplate(
        name="web-server",
        resource_path="Dockerfile.code-sandbox.web-server",
        default_output="Dockerfile.web-server",
        description="Legacy alias for code-web-server.",
    ),
}


def _resolve_template(template: str) -> DockerfileTemplate:
    normalized = (template or "").strip()
    if normalized in _AVAILABLE_TEMPLATES:
        return _AVAILABLE_TEMPLATES[normalized]
    valid = ", ".join(_PRIMARY_TEMPLATE_NAMES)
    error(f"Unknown Dockerfile template '{template}'. Valid templates: {valid}")


def _read_template_file(template: DockerfileTemplate) -> str:
    path = _TEMPLATE_ROOT / template.resource_path
    if not path.is_file():
        raise FileNotFoundError(f"Dockerfile template resource not found: {path}")
    return path.read_text(encoding="utf-8")


def _render_template_content(content: str, output_name: str) -> str:
    for dockerfile_name in (
        "__SANDBOX_DOCKERFILE_NAME__",
        "Dockerfile.install-package",
        "Dockerfile.install-skills",
        "Dockerfile.web-server",
    ):
        content = content.replace(dockerfile_name, output_name)
    return content


def init_command(
    template: str = typer.Option(
        "package",
        "--template",
        "-t",
        help=(
            "Dockerfile template to generate. Available: "
            f"{', '.join(_PRIMARY_TEMPLATE_NAMES)}. "
            "Legacy aliases: package, web-server. "
            "Also accepts skills as an alias for skill."
        ),
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output Dockerfile path. Defaults to the template's filename.",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Overwrite the output file if it already exists.",
    ),
) -> None:
    """Create a Dockerfile template for a custom sandbox image."""
    selected = _resolve_template(template)
    output_path = output or Path(selected.default_output)
    output_path = output_path.expanduser()

    if output_path.exists() and not force:
        error(f"{output_path} already exists. Use --force to overwrite it.")

    try:
        content = _render_template_content(
            _read_template_file(selected), output_path.name
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")

        dockerignore_created = create_dockerignore_file(str(Path.cwd()))
        if dockerignore_created:
            typer.echo("Created .dockerignore at current directory")
        else:
            typer.echo("Skipping .dockerignore (already exists)")
    except Exception as exc:
        error(str(exc))

    typer.echo(f"Dockerfile template '{selected.name}' written to {output_path}")
