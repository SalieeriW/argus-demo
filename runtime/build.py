"""Package the exact module from a reviewed Git revision. No checkout or working tree needed."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).parent


def assemble(repository: Path, ref: str, image: str) -> str:
    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", "-C", str(repository), *args])

    commit = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    with TemporaryDirectory() as folder:
        context = Path(folder)
        for file in ("Dockerfile", "pyproject.toml", "uv.lock", "http_service.py"):
            (context / file).write_bytes((ROOT / file).read_bytes())
        for name in ("api.py", "estimate.py"):
            (context / name).write_bytes(git("cat-file", "blob", f"{commit}:{name}"))
        inventory = {
            file.name: hashlib.sha256(file.read_bytes()).hexdigest()
            for file in sorted(context.iterdir())
        }
        version = hashlib.sha256(json.dumps(inventory).encode()).hexdigest()
        (context / "identity.json").write_text(json.dumps(dict(commit=commit, version=version)))
        tag = f"{image}:{version}"
        subprocess.run(
            ["docker", "build", "--build-arg", f"REVISION={commit}", "--tag", tag, folder],
            check=True,
        )
    return tag


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("ref")
    parser.add_argument("--image", default="delivery-estimator")
    args = parser.parse_args()
    print(assemble(args.repository, args.ref, args.image))


if __name__ == "__main__":
    main()
