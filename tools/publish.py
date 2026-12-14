"""Explicit main-only publisher. Never upload a working directory or a user-supplied URL."""

import argparse
import json
import os
from pathlib import Path
import tempfile
import time
from urllib.request import urlopen

from build_public import GITHUB, HUB, OUT, REPO, build, git
from check import read, require

OWNER = REPO.split("/")[0]


def report(line):
    print(line, flush=True)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(line + "\n\n")


def check_main():
    require(os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == "refs/heads/main"
            and os.getenv("DEO_PUBLISH") == "enabled", "publication disabled or wrong target")
    head = git("rev-parse", "HEAD")
    require(head == os.getenv("GITHUB_SHA") and not git("status", "--porcelain", "--untracked-files=no"),
            "checkout is not the requested clean commit")
    remote = git("ls-remote", "--exit-code", f"{GITHUB}.git", "refs/heads/main")
    require(remote.split()[0] == head, "main advanced; run the latest commit instead")


def public_bytes(url):
    with urlopen(url, timeout=30) as response:
        return response.read()


def check_hub(files, sha=None):
    info = json.loads(public_bytes(f"https://huggingface.co/api/datasets/{REPO}"))
    require(info["private"] is False and info["id"] == REPO, "dataset not public")
    require(not sha or info["sha"] == sha, "dataset head differs from upload")
    for name, data in files.items():
        require(public_bytes(f"{HUB}/resolve/{info['sha']}/{name}") == data, f"Hub mismatch: {name}")
    return info["sha"]


def sync_hub(api, files):
    from huggingface_hub import CommitOperationAdd
    from huggingface_hub.errors import RepositoryNotFoundError

    require(api.whoami()["name"].lower() == OWNER, "wrong Hugging Face user")
    try:
        info = api.dataset_info(REPO)
    except RepositoryNotFoundError:
        api.create_repo(REPO, repo_type="dataset", private=False, exist_ok=False)
        info = api.dataset_info(REPO)
    require(info.id == REPO and info.private is False and not info.gated, "wrong, private or gated dataset")
    names = {x.rfilename for x in (info.siblings or [])} - {".gitattributes"}
    require(not names or names == set(files), "unexpected files in destination; inspect before publishing")
    if names:
        current = {n: public_bytes(f"{HUB}/resolve/{info.sha}/{n}") for n in names}
        require(b"# DEO MAP:" in current["README.md"] and GITHUB.encode() in current["README.md"],
                "not a managed dataset")
        if current == files:
            return info.sha
    check_main()
    commit = api.create_commit(
        repo_id=REPO, repo_type="dataset", parent_commit=info.sha,
        operations=[CommitOperationAdd(path_in_repo=n, path_or_fileobj=data) for n, data in files.items()],
        commit_message=f"DEO MAP from {os.environ['GITHUB_SHA']}",
    )
    return commit.oid


def sources(notebook):
    # Kaggle may split source strings, add execution metadata and fill in outputs.
    return [(c["cell_type"], "".join(c["source"]).replace("\r\n", "\n").rstrip())
            for c in notebook["cells"]]


def pull(api, slug):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "replay.ipynb"
        path.touch()
        api.kernels_pull(slug, str(path), metadata=True)
        meta = read(path.parent / "kernel-metadata.json")
        require(meta["id"].lower() == slug and meta["is_private"] is False, "wrong or private notebook")
        require(not any(meta[k] for k in ("enable_gpu", "enable_tpu", "enable_internet")),
                "unexpected compute or internet settings")
        return sources(read(path))


def wait_for_run(api, ref):
    for _ in range(60):
        state = api.kernels_status(ref).status.name
        if state == "COMPLETE":
            return
        require(state in ("NEW_SCRIPT", "QUEUED", "RUNNING"), f"{ref}: {state}; inspect on Kaggle")
        time.sleep(10)
    raise TimeoutError(f"{ref}: execution still unconfirmed; do not resubmit blindly")


def sync_notebook(api, folder):
    from requests.exceptions import HTTPError

    meta = read(folder / "kernel-metadata.json")
    slug = meta["id"]
    wanted = sources(read(folder / "replay.ipynb"))
    ref = slug
    # Search results can lag a push; check this exact address before every write.
    try:
        previous = pull(api, slug)
    except HTTPError as exc:
        if exc.response is None or exc.response.status_code != 404:
            raise
        previous = None
    if previous is not None:
        require(GITHUB in previous[0][1] and "Record SHA-256:" in previous[-1][1],
                f"{slug}: refusing to replace an unrelated notebook")
    if previous != wanted:
        check_main()
        result = api.kernels_push(str(folder), timeout="600")
        require(result and not result.error and result.version_number, f"{slug}: push failed")
        ref = f"{slug}/{result.version_number}"
        report(f"Pushed {ref}; awaiting execution.")
    wait_for_run(api, ref)
    require(pull(api, slug) == wanted, f"{slug}: remote cells differ")
    report(f"Verified [Kaggle: {slug}](https://www.kaggle.com/code/{slug}) (COMPLETE)")


def sync_kaggle(api, folders):
    require((api.get_config_value("username") or "").lower() == OWNER, "wrong Kaggle user")
    for folder in folders:
        sync_notebook(api, folder)


def publish(stage):
    check_main()
    files = build()
    for name, data in files.items():
        require((OUT / name).read_bytes() == data, f"prepared file changed: {name}")
    dataset = {n[3:]: body for n, body in files.items() if n.startswith("hf/")}
    if stage == "hf":
        from huggingface_hub import HfApi
        sha = sync_hub(HfApi(token=os.environ["HF_TOKEN"]), dataset)
        check_hub(dataset, sha)
        report(f"Verified [Hugging Face snapshot]({HUB}/tree/{sha}) anonymously.")
    else:
        # Also enforce order when only the second step is retried.
        check_hub(dataset)
        require(os.getenv("KAGGLE_API_TOKEN"), "missing Kaggle token")
        from kaggle import api
        folders = sorted((OUT / n).parent for n in files if n.endswith("/kernel-metadata.json"))
        sync_kaggle(api, folders)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["hf", "kaggle"])
    publish(parser.parse_args().stage)
