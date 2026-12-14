"""Collect upstream notices from the pinned local server dependencies, offline."""

import json
import re
from importlib import metadata
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "backend"
LEGAL = re.compile(r"^(?:licen[cs]e|copying|copyright|notice|thirdparty)", re.IGNORECASE)
parts = [
    """# DebugLens third-party notices

The [project license](LICENSE) reserves all rights to the original code.
Each dependency retains its own terms. Keep the applicable attribution,
copyright and permission statements, disclaimers and license texts with
redistributed copies. Record changes when the applicable license requires it.

## Browser distribution

The [browser license appendix](frontend/public/THIRD_PARTY_NOTICES.md) is part
of these notices. It includes the full upstream notices for React, Monaco,
Lucide, their dependencies and other frontend packages. Vite copies the
appendix into the website. Keep the file with the JavaScript, CSS and fonts.
The site footer links to it. The same icon credits apply to the UI screenshots.
Codicons by Microsoft are distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The screenshots show the original glyphs in the application interface.

## Server and development dependencies

The source checkout provides installation instructions and lockfiles. This
inventory reproduces the notices shipped with the pinned Python distributions,
the server npm runtime dependencies and the PMD distribution. For reference,
the browser appendix also includes the Mozilla Public License 2.0 text.
For Psycopg see the LGPL text below, the incorporated
[GNU GPL version 3](https://www.gnu.org/licenses/gpl-3.0.html) and
[upstream sources](https://github.com/psycopg/psycopg).

The hosted API runs on the server. Before distributing a container or bundled
toolchain, inventory its exact OS packages, native libraries, Java dependencies
and binaries separately. Supply corresponding source, relinking materials
and additional notices where applicable. This source inventory does not
authorize binary redistribution.

PMD acknowledgement

> This product includes software developed in part by support from
> the Defense Advanced Research Project Agency (DARPA)

Regenerate with the project virtual environment, both npm installations
and PMD available. Run `python tools/server_notices.py` at the repository
root and `npm run notices` in frontend. Review changes before release."""
]


def read(path):
    return path.read_text(encoding="utf-8-sig")


def add(title, texts):
    if not texts:
        raise ValueError(f"Missing notices for {title}")
    parts.append("## " + title)
    for filename, body in texts:
        clean = "\n".join(line.rstrip() for line in body.splitlines()).strip()
        if not clean or "~~~~~~~~" in clean or "\ufffd" in clean:
            raise ValueError(f"Review license text for {title}")
        # Indent reStructuredText heading rules that Git would flag as merge markers.
        clean = re.sub(r"(?m)^=======$", " =======", clean)
        parts.append(f"### {filename}\n\n~~~~~~~~text\n{clean}\n~~~~~~~~")


def python_notices():
    for spec in read(API / "requirements.txt").splitlines():
        name, version = spec.split("==")
        dist = metadata.distribution(name)
        if dist.version != version:
            raise ValueError(f"Install {spec}")
        files = sorted(
            p
            for p in dist.files
            if ".dist-info/" in str(p)
            and ("licenses/" in str(p) or LEGAL.match(p.name))
        )
        add(
            f"Python · {name} {version}",
            [(p.name, read(dist.locate_file(p))) for p in files],
        )


def npm_notices():
    modules = API / "node_modules"
    # These releases include their terms in READMEs or package metadata.
    mit = read(modules / "imurmurhash/README.md").split("License (MIT)")[-1]
    mit_terms = mit[mit.index("Permission is hereby granted") :]
    fallback = {
        "keyv": "MIT © Jared Wray\n\n" + mit_terms,
        "natural-compare": "Copyright (c) 2012-2015 Lauri Rooden\n\n" + mit_terms,
        "imurmurhash": mit,
        "esrecurse": read(modules / "esrecurse/README.md").split("### License")[-1],
        "@humanfs/types": "Author: Nicholas C. Zakas\n\n"
        + read(modules / "@eslint/config-array/LICENSE"),
    }
    for path, entry in json.loads(read(API / "package-lock.json"))["packages"].items():
        if not path or entry.get("dev"):
            continue
        package = API / path
        pkg = json.loads(read(package / "package.json"))
        name = pkg["name"]
        if pkg["version"] != entry["version"] or not path.endswith(
            "node_modules/" + name
        ):
            raise ValueError(f"Run npm ci in backend for {path}")
        texts = [
            (p.name, read(p))
            for p in sorted(package.iterdir())
            if p.is_file() and LEGAL.match(p.name)
        ]
        if not texts and name in fallback:
            texts = [("Package attribution and license", fallback[name])]
        add(f"npm · {name} {entry['version']} ({entry['license']})", texts)


def java_notices():
    dist = API / "pmd-bin-7.17.0"
    add("PMD 7.17.0", [("LICENSE", read(dist / "LICENSE"))])
    # Include the additional license files embedded by the selected jars.
    dockerfile = read(API / "Dockerfile")
    for pattern in re.findall(r"[\w.-]+-\*\.jar", dockerfile):
        for jar in sorted((dist / "lib").glob(pattern)):
            with ZipFile(jar) as z:
                texts = [
                    (n, z.read(n).decode("utf-8-sig"))
                    for n in z.namelist()
                    if Path(n).parent == Path("META-INF")
                    and not n.endswith("/")
                    and LEGAL.match(Path(n).name)
                ]
            if texts:
                add(jar.name, texts)


if __name__ == "__main__":
    python_notices()
    npm_notices()
    java_notices()
    (ROOT / "THIRD_PARTY_NOTICES.md").write_text(
        "\n\n".join(parts) + "\n", encoding="utf-8", newline="\n"
    )
