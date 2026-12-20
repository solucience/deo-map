"""Manual publishing only. The single allowed dataset must already exist and be public."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from urllib.error import HTTPError

from build_lab import DATASET, HF_SITE, HUB, KAGGLE_SITE, REV, SITE, SLUG, build, require
from check_lab import cells, test_tables

sys.path.append(str(Path(__file__).resolve().parents[1]))
from publish import (check_hub, git, owned_notebook, pull, report, wait_for_run)


def guard():
    require(os.environ.get("GITHUB_REPOSITORY") == "solucience/deo-map" and
            os.environ.get("GITHUB_REF") == "refs/heads/main" and
            os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch",
            "Manual dispatch on solucience/deo-map main only")
    head = git("rev-parse", "HEAD")
    require(head == os.environ["GITHUB_SHA"] and not git("status", "--porcelain", "--untracked-files=no"),
            "Unreviewed publisher changes")
    main = git("ls-remote", "--exit-code", "https://github.com/solucience/deo-map.git", "refs/heads/main")
    require(main.split()[0] == head, "Publisher moved; review the new main")


def publish_hub(files):
    from huggingface_hub import CommitOperationAdd, HfApi

    api = HfApi(endpoint="https://huggingface.co", token=os.environ["HF_TOKEN"])
    require(api.whoami()["name"].lower() == "solucience", "Wrong Hub account")
    info = api.dataset_info(DATASET)
    require(info.id == DATASET and info.private is False and not info.gated, "Hub access mismatch")
    existing = {s.rfilename for s in info.siblings} - {".gitattributes"}
    if existing:
        require(existing == set(files), "Unexpected Hub files; refusing to replace")
        if info.sha != "51523428636bfcd11c0773527ee262afa024d55f":
            return check_hub(files, info.sha, DATASET)
        # Only the outbound link in the original, byte-verified card may change.
        old_card = files["README.md"].replace(HF_SITE.encode(), SITE.encode())
        check_hub({**files, "README.md": old_card}, info.sha, DATASET)
        files = {"README.md": files["README.md"]}
    guard()
    commit = api.create_commit(
        repo_id=DATASET, repo_type="dataset", parent_commit=info.sha,
        operations=[CommitOperationAdd(path_in_repo=n, path_or_fileobj=b) for n, b in files.items()],
        commit_message=f"DEO Robustness Lab: AIMO INTERP evidence replay from {REV}")
    return commit.oid


def verify_hub(files, revision):
    require(revision and len(revision) == 40, "Hub revision missing")
    for attempt in range(6):
        try:
            check_hub(files, revision, DATASET)
            break
        except (HTTPError, ValueError):
            if attempt == 5:
                raise
            time.sleep(5)
    # check_hub requires every anonymous download to equal these bytes.
    result = test_tables(files)
    report(f"Verified [HF snapshot]({HUB}/tree/{revision}) anonymously; {len(files)} files, {result}")


def publish_kaggle(folder, notebook):
    from kaggle import api

    require((api.get_config_value("username") or "").lower() == "solucience", "Wrong Kaggle owner")
    ref = SLUG
    expected = cells(notebook)
    exists = owned_notebook(api, SLUG, False)
    remote = pull(api, SLUG) if exists else None
    if remote != expected:
        previous = [(kind, text.replace(KAGGLE_SITE, SITE) if kind == "markdown" else text)
                    for kind, text in expected]
        require(not exists or remote == previous, "Refusing to replace a different notebook")
        guard()
        result = api.kernels_push(str(folder), timeout="600")
        require(result and not result.error and result.version_number, "Kaggle push rejected")
        ref = f"{SLUG}/{result.version_number}"
        report(f"Submitted {ref}")
    wait_for_run(api, ref)
    require(pull(api, SLUG) == cells(notebook), "Remote cells differ")
    report(f"Verified [public Kaggle notebook](https://www.kaggle.com/code/{SLUG}) COMPLETE; "
           f"{len(notebook['cells'])} cells matched; CPU only, internet disabled.")


def main(stage):
    guard()
    files = build(Path("lab-source"))
    for name, data in files.items():
        require((Path("lab-out") / name).read_bytes() == data, "Tested artifact changed")
    digest = sha256(json.dumps({k: sha256(v).hexdigest() for k, v in files.items()},
                               sort_keys=True).encode()).hexdigest()
    hub = {k[3:]: v for k, v in files.items() if k.startswith("hf/")}
    if stage == "hub":
        revision = publish_hub(hub)
        verify_hub(hub, revision)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"revision={revision}\nverified={digest}\n")
    elif stage == "kaggle":
        require(os.environ.get("VERIFIED") == digest, "Missing matching HF verification")
        verify_hub(hub, os.environ["HF_REVISION"])
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("replay.ipynb", "kernel-metadata.json"):
                (Path(tmp) / name).write_bytes(files["kaggle/" + name])
            publish_kaggle(Path(tmp), json.loads(files["kaggle/replay.ipynb"]))
    else:
        raise ValueError("Unknown platform")


if __name__ == "__main__":
    main(sys.argv[1])
