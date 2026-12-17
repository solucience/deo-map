"""Explicit main-only publisher. Never upload a working directory or a user-supplied URL."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import time
from urllib.request import urlopen

from build_public import DATASET, GITHUB, OUT, REPO, SINGLES, build, git
from check import read, require

OWNER = REPO.split("/")[0]


def report(line):
    print(line, flush=True)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(line + "\n\n")


def check_main():
    single = os.getenv("DEO_RECORD", "")
    mode = os.getenv("DEO_PUBLISH")
    require(os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == "refs/heads/main"
            and (mode == "single" and single in SINGLES or not single and mode in ("private", "enabled")),
            "publication disabled or wrong target")
    if mode in ("private", "single"):
        require(os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch", "manual dispatch only")
    head = git("rev-parse", "HEAD")
    require(head == os.getenv("GITHUB_SHA") and not git("status", "--porcelain", "--untracked-files=no"),
            "checkout is not the requested clean commit")
    remote = git("ls-remote", "--exit-code", f"{GITHUB}.git", "refs/heads/main")
    require(remote.split()[0] == head, "main advanced; run the latest commit instead")


def public_bytes(url):
    with urlopen(url, timeout=30) as response:
        return response.read()


def check_hub(files, sha=None, dataset=DATASET):
    info = json.loads(public_bytes(f"https://huggingface.co/api/datasets/{dataset}"))
    require(info["private"] is False and info["id"].lower() == dataset.lower(), "dataset not public")
    require(not sha or info["sha"] == sha, "dataset head differs from upload")
    for name, data in files.items():
        url = f"https://huggingface.co/datasets/{dataset}/resolve/{info['sha']}/{name}"
        require(public_bytes(url) == data, f"Hub mismatch: {name}")
    return info["sha"]


def private_bytes(api, sha, name):
    path = api.hf_hub_download(DATASET, name, repo_type="dataset", revision=sha, force_download=True)
    return Path(path).read_bytes()


def check_private_hub(api, files, sha):
    info = api.dataset_info(DATASET)
    require(info.id.lower() == REPO and info.private is True and info.sha == sha,
            "private dataset or revision changed")
    for name, data in files.items():
        require(private_bytes(api, sha, name) == data, f"Hub mismatch: {name}")


def sync_hub(api, files, private=False, dataset=DATASET):
    from huggingface_hub import CommitOperationAdd
    from huggingface_hub.errors import RepositoryNotFoundError

    require(dataset == DATASET or (not private and dataset in SINGLES.values()), "wrong dataset target")
    require(api.whoami()["name"].lower() == OWNER, "wrong Hugging Face user")
    try:
        info = api.dataset_info(dataset)
    except RepositoryNotFoundError:
        require(not private, "private test requires an existing dataset")
        check_main()
        api.create_repo(dataset, repo_type="dataset", private=False, exist_ok=False)
        info = api.dataset_info(dataset)
    require(info.id.lower() == dataset.lower() and info.private is private and not info.gated,
            "wrong dataset, visibility or access policy")
    names = {x.rfilename for x in (info.siblings or [])} - {".gitattributes"}
    require(not names or names == set(files), "unexpected files in destination; inspect before publishing")
    if names:
        current = {n: private_bytes(api, info.sha, n) if private else
                   public_bytes(f"https://huggingface.co/datasets/{dataset}/resolve/{info.sha}/{n}") for n in names}
        require(b"# DEO MAP:" in current["README.md"] and GITHUB.encode() in current["README.md"],
                "not a managed dataset")
        if current == files:
            return info.sha
    check_main()
    commit = api.create_commit(
        repo_id=dataset, repo_type="dataset", parent_commit=info.sha,
        operations=[CommitOperationAdd(path_in_repo=n, path_or_fileobj=data) for n, data in files.items()],
        commit_message=f"DEO MAP from {os.environ['GITHUB_SHA']}",
    )
    return commit.oid


def sources(notebook):
    # Kaggle may split source strings, add execution metadata and fill in outputs.
    return [(c["cell_type"], "".join(c["source"]).replace("\r\n", "\n").rstrip())
            for c in notebook["cells"]]


def pull(api, slug, private=False):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "replay.ipynb"
        path.touch()
        api.kernels_pull(slug, str(path), metadata=True)
        meta = read(path.parent / "kernel-metadata.json")
        require(meta["id"].lower() == slug and meta["is_private"] is private, "wrong notebook or visibility")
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


def owned_notebook(api, slug, private):
    # A direct lookup of an unallocated Kaggle slug may give 403, not 404.
    # Only use the owner's authenticated inventory for new, content-addressed trials.
    token = None
    for _ in range(100):
        page = api.kernels_list_with_response(mine=True, page_size=100, page_token=token)
        require(page and page.kernels is not None, "missing Kaggle inventory")
        for entry in page.kernels:
            require(entry and entry.ref, "incomplete Kaggle inventory")
            if entry.ref.lower() == slug:
                require(entry.is_private is private, "existing trial is not private" if private
                        else "refusing to publish over a private notebook")
                return True
        if not page.next_page_token:
            return False
        require(token != page.next_page_token, "Kaggle inventory stalled")
        token = page.next_page_token
    raise ValueError("incomplete Kaggle pagination")


def sync_notebook(api, folder, private=False, standalone=False):
    from requests.exceptions import HTTPError

    meta = read(folder / "kernel-metadata.json")
    require(meta["is_private"] is private and meta["id"].startswith(OWNER + "/"),
            "wrong notebook target")
    slug = meta["id"]
    wanted = sources(read(folder / "replay.ipynb"))
    ref = slug
    if private:
        previous = pull(api, slug, True) if owned_notebook(api, slug, True) else None
        require(previous is None or previous == wanted, "refusing to replace an existing trial")
    elif standalone:
        previous = pull(api, slug) if owned_notebook(api, slug, False) else None
    else:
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
    require(pull(api, slug, private) == wanted, f"{slug}: remote cells differ")
    report(f"Verified [Kaggle: {slug}](https://www.kaggle.com/code/{slug}) (COMPLETE)")


def sync_kaggle(api, folders, private=False, single=""):
    require((api.get_config_value("username") or "").lower() == OWNER, "wrong Kaggle user")
    if single:
        require(not private and single in SINGLES and [f.name for f in folders] == [single],
                "wrong standalone notebook set")
        sync_notebook(api, folders[0], standalone=True)
        return
    for folder in folders:
        if not private:
            sync_notebook(api, folder)
            continue
        # Never stage a private trial at the production slug or modify the artifact.
        with tempfile.TemporaryDirectory() as work:
            trial = Path(work)
            meta = read(folder / "kernel-metadata.json")
            body = (folder / "replay.ipynb").read_bytes()
            suffix = sha256(body).hexdigest()[:12]
            meta.update(title=f"DEO MAP Trial {folder.name} {suffix}",
                        id=f"{OWNER}/deo-map-trial-{folder.name.lower()}-{suffix}", is_private=True)
            (trial / "kernel-metadata.json").write_text(json.dumps(meta), encoding="utf-8")
            (trial / "replay.ipynb").write_bytes(body)
            sync_notebook(api, trial, private=True)


def publish(stage):
    check_main()
    private = os.getenv("DEO_PUBLISH") == "private"
    single = os.getenv("DEO_RECORD", "")
    target = SINGLES.get(single, DATASET)
    files = build(single)
    for name, data in files.items():
        require((OUT / name).read_bytes() == data, f"prepared file changed: {name}")
    dataset = {n[3:]: body for n, body in files.items() if n.startswith("hf/")}
    digest = sha256(json.dumps({n: sha256(b).hexdigest() for n, b in files.items()},
                               sort_keys=True).encode()).hexdigest()
    if stage == "hf":
        from huggingface_hub import HfApi
        api = HfApi(token=os.environ["HF_TOKEN"])
        sha = sync_hub(api, dataset, private, target)
        if private:
            check_private_hub(api, dataset, sha)
            report("Verified four private Hugging Face files by authenticated download.")
        else:
            check_hub(dataset, sha, target)
            report(f"Verified [Hugging Face snapshot](https://huggingface.co/datasets/{target}/tree/{sha}) anonymously.")
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
                out.write(f"verified={digest}\n")
    else:
        if private or single:
            require(os.getenv("VERIFIED_EDITION") == digest, "Hub verification missing")
        if not private:
            check_hub(dataset, dataset=target)
        require(os.getenv("KAGGLE_API_TOKEN"), "missing Kaggle token")
        from kaggle import api
        folders = sorted((OUT / n).parent for n in files if n.endswith("/kernel-metadata.json"))
        sync_kaggle(api, folders, private, single)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["hf", "kaggle"])
    publish(parser.parse_args().stage)
