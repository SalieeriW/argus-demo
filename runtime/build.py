"""Build the ETA service and its runtime entirely from committed Git objects."""

import argparse
import hashlib
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

RUNTIME_FILES = ("Dockerfile", "pyproject.toml", "uv.lock", "http_service.py")


@dataclass(frozen=True)
class Source:
    repository: Path

    def git(self, *args: str) -> bytes:
        return subprocess.check_output(["git", "-C", str(self.repository), *args])

    def resolve(self, ref: str) -> str:
        value = self.git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
        return value.decode().strip()

    def files(self, service: str, runtime: str) -> dict[str, bytes]:
        entries = {name: f"{runtime}:runtime/{name}" for name in RUNTIME_FILES}
        entries.update({name: f"{service}:{name}" for name in ("api.py", "estimate.py")})
        return {name: self.git("cat-file", "blob", key) for name, key in entries.items()}


def assemble(repository: Path, ref: str, image: str, runtime_ref: str | None = None) -> str:
    source = Source(repository)
    commit = source.resolve(ref)
    runtime = source.resolve(runtime_ref) if runtime_ref else commit
    files = source.files(commit, runtime)
    inventory = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    manifest = dict(commit=commit, runtime=runtime, inputs=inventory)
    version = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    tag = f"{image}:{version}"
    with TemporaryDirectory() as folder:
        context = Path(folder)
        for name, content in files.items():
            (context / name).write_bytes(content)
        identity = dict(commit=commit, runtime=runtime, version=version)
        (context / "identity.json").write_text(json.dumps(identity))
        labels = {
            "org.opencontainers.image.revision": commit,
            "org.opencontainers.image.version": version,
            "org.argus.runtime.revision": runtime,
        }
        options = [f"--label={key}={value}" for key, value in labels.items()]
        subprocess.run(["docker", "build", *options, "--tag", tag, folder], check=True)
    return tag


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("ref")
    parser.add_argument("--runtime-ref", help="Explicit adapter revision for older service commits")
    parser.add_argument("--image", default="delivery-estimator")
    args = parser.parse_args()
    print(assemble(args.repository, args.ref, args.image, args.runtime_ref))


if __name__ == "__main__":
    main()
