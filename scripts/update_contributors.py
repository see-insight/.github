"""Update the SEE-Insight organization profile contributor showcase."""

import html
import json
import subprocess
from pathlib import Path

ORGANIZATION = "see-insight"
AVATAR_SIZE = 50

README_PATH = Path(__file__).resolve().parents[1] / "profile" / "README.md"

START_MARKER = "<!-- CONTRIBUTORS:START -->"
END_MARKER = "<!-- CONTRIBUTORS:END -->"


def run_gh(*args):
    """Execute a GitHub CLI command and return its output."""
    result = subprocess.run(
        ["gh", *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def get_repositories():
    """Retrieve public, non-forked organization repositories."""
    output = run_gh(
        "repo", "list", ORGANIZATION,
        "--visibility", "public",
        "--limit", "1000",
        "--json", "name,isFork",
    )

    repositories = json.loads(output)

    return [
        repo["name"]
        for repo in repositories
        if not repo["isFork"]
    ]


def get_contributors(repositories):
    """Collect and deduplicate contributors across repositories."""
    contributors = {}

    for repo in repositories:
        print(f"Fetching contributors from {repo}...")

        output = run_gh(
            "api",
            "--paginate",
            "--slurp",
            f"repos/{ORGANIZATION}/{repo}/contributors?per_page=100",
        )

        pages = json.loads(output)

        for page in pages:
            for contributor in page:
                if contributor.get("type") != "User":
                    continue

                contributors[contributor["id"]] = contributor

    return sorted(
        contributors.values(),
        key=lambda contributor: contributor["login"].lower(),
    )


def generate_html(contributors, repository_count):
    """Generate clickable contributor avatars."""
    lines = ['<p align="center">']

    for contributor in contributors:
        login = html.escape(contributor["login"], quote=True)
        avatar = html.escape(contributor["avatar_url"], quote=True)
        url = html.escape(contributor["html_url"], quote=True)

        lines.append(
            f'  <a href="{url}">'
            f'<img src="{avatar}" '
            f'width="{AVATAR_SIZE}" height="{AVATAR_SIZE}" '
            f'alt="{login}" title="{login}" /></a>'
        )

    lines.append("</p>")
    lines.append("")
    lines.append('<p align="center">')
    lines.append(
        f"  <sub>{len(contributors)} contributors across "
        f"{repository_count} original public repositories</sub>"
    )
    lines.append("</p>")

    return "\n".join(lines)


def update_readme(contributor_html):
    """Replace only the generated contributor section."""
    content = README_PATH.read_text(encoding="utf-8")

    if (
        content.count(START_MARKER) != 1
        or content.count(END_MARKER) != 1
    ):
        raise ValueError("Expected exactly one pair of contributor markers.")

    start = content.index(START_MARKER) + len(START_MARKER)
    end = content.index(END_MARKER)

    if start > end:
        raise ValueError("Contributor markers are in the wrong order.")

    updated_content = (
        content[:start]
        + "\n"
        + contributor_html
        + "\n"
        + content[end:]
    )

    if updated_content == content:
        print("Contributor section is already up to date.")
        return

    README_PATH.write_text(updated_content, encoding="utf-8")
    print("README contributor section updated successfully.")


def main():
    """Generate and update the contributor showcase."""
    repositories = get_repositories()

    print(f"Found {len(repositories)} eligible repositories.")

    contributors = get_contributors(repositories)

    print(f"Found {len(contributors)} unique contributors.")

    if not contributors:
        raise RuntimeError("No contributors found. README was not modified.")

    contributor_html = generate_html(
        contributors,
        len(repositories),
    )

    update_readme(contributor_html)


if __name__ == "__main__":
    main()