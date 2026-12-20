"""Offline publication tests. No network, credentials or writes outside a temporary folder."""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from types import SimpleNamespace as NS
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import build_public as editions
import publish


class PublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.out = Path(cls.temp.name).resolve() / "dist-public"
        cls.files = editions.build()
        with patch.object(editions, "ROOT", cls.out.parent), patch.object(editions, "OUT", cls.out):
            editions.write(cls.files)
        cls.dataset = {k[3:]: v for k, v in cls.files.items() if k.startswith("hf/")}
        cls.folder = cls.out / "kaggle" / "DM-001"
        cls.meta = editions.read(cls.folder / "kernel-metadata.json")
        cls.notebook = editions.read(cls.folder / "replay.ipynb")

    def test_rebuild_and_join(self):
        self.assertEqual(self.files, editions.build())
        self.assertEqual(set(self.dataset), {"records.jsonl", "controls.jsonl", "README.md", "LICENSE"})
        records = [json.loads(row) for row in self.dataset["records.jsonl"].splitlines()]
        cases = [json.loads(row) for row in self.dataset["controls.jsonl"].splitlines()]
        self.assertEqual(len({c["case_id"] for c in cases}), len(cases))
        self.assertEqual({r["id"] for r in records}, {c["id"] for c in cases})
        for record in records:
            self.assertRegex(record["record_url"], r"/blob/[0-9a-f]{40}/records/")
            rows = [c for c in cases if c["id"] == record["id"]]
            for case in rows:
                self.assertEqual(case["revision"], record["revision"])
                self.assertEqual(case["map_sha256"], record["map_sha256"])
                self.assertTrue(json.loads(case["input_json"]))
                self.assertTrue(json.loads(case["observed_json"]))
            if record["id"] == "DM-002":
                self.assertEqual([c["reuse_action"] for c in rows if c["kind"] == "path"],
                                 ["NOT_SCORED"] * 3)
            if record["id"] == "DM-003":
                self.assertEqual(len(rows), 12)
                self.assertTrue(all(c["reuse_action"] == "NOT_SCORED" for c in rows))
                both = next(c for c in rows if c["case_id"].endswith("-main-both"))
                obs = json.loads(both["observed_json"])
                self.assertEqual((obs["transfer_paths"], obs["abstain"], obs["direct_B_A"]),
                                 (48, 5, [0, 0]))

    def test_referrals_only_in_public_navigation(self):
        self.assertEqual(self.dataset["README.md"].count(editions.HUB_REFERRAL.encode()), 1)
        for name, data in self.files.items():
            if name.endswith(".jsonl"):
                self.assertNotIn(b"utm_source", data)
            if name.endswith(".ipynb"):
                tagged = [kind for kind, source in publish.sources(json.loads(data))
                          if editions.KAGGLE_REFERRAL in source]
                self.assertEqual(tagged, ["markdown"])

    def test_workflow_and_dataset_configs(self):
        import yaml

        card = yaml.safe_load(self.dataset["README.md"].decode().split("---", 2)[1])
        self.assertEqual({x["config_name"] for x in card["configs"]}, {"records", "controls"})
        for config in card["configs"]:
            self.assertIn(config["data_files"][0]["path"], self.dataset)
        flow = yaml.safe_load((editions.ROOT / ".github/workflows/publish-map.yml").read_text("utf-8"))
        self.assertEqual(flow["on"]["push"]["branches"], ["main"])
        self.assertFalse(flow["on"]["workflow_dispatch"]["inputs"]["publish"]["default"])
        self.assertFalse(flow["on"]["workflow_dispatch"]["inputs"]["rehearsal"]["default"])
        for key in editions.SINGLES:
            flag = "publish_" + key.lower().replace("-", "")
            self.assertFalse(flow["on"]["workflow_dispatch"]["inputs"][flag]["default"])
            self.assertIn(f"inputs.{flag} && '{key}'", flow["jobs"]["editions"]["env"]["SINGLE"])
        self.assertNotIn("DEO_RECORD", flow["jobs"]["editions"]["env"])
        steps = flow["jobs"]["editions"]["steps"]
        gate = next(s for s in steps if s.get("id") == "gate")
        self.assertIn('echo "DEO_RECORD=$SINGLE" >> "$GITHUB_ENV"', gate["run"])
        self.assertIn("!contains(github.event.head_commit.message, '[github-only]')", gate["env"]["REQUESTED"])
        self.assertEqual(steps[-2]["id"], "hub")
        self.assertIn("steps.hub.outcome == 'success'", steps[-1]["if"])
        self.assertEqual(set(steps[-2]["env"]), {"HF_TOKEN"})
        self.assertEqual(set(steps[-1]["env"]), {"KAGGLE_API_TOKEN", "VERIFIED_EDITION"})
        self.assertIn("steps.hub.outputs.verified", steps[-1]["env"]["VERIFIED_EDITION"])

    def test_offline_replay_and_rerun(self):
        import nbformat

        slugs = set()
        for folder in sorted((self.out / "kaggle").iterdir()):
            meta = editions.read(folder / "kernel-metadata.json")
            self.assertNotIn(meta["id"], slugs)
            slugs.add(meta["id"])
            self.assertFalse(any(meta[k] for k in ("enable_gpu", "enable_tpu", "enable_internet", "is_private")))
            nb = nbformat.read(folder / meta["code_file"], as_version=4)
            nbformat.validate(nb)
            codes = [c.source for c in nb.cells if c.cell_type == "code"]
            env = {}
            with redirect_stdout(io.StringIO()):
                for code in codes:
                    exec(code, env)
                # A reader can rerun an earlier check after exploring later cells.
                exec(codes[1], env)
                if folder.name == "DM-002":
                    self.assertEqual(len(env["outputs"]), 3)
                    exec(codes[-1].replace("steps = (2, 4)", "steps = (1, 4)"), env)
                    self.assertEqual(len(env["outputs"]), 1)
                if folder.name == "DM-003":
                    self.assertEqual(env["missing"], {(6, 0): 3, (4, 2): 2})
                    self.assertEqual(env["direct_correct"], 48)

    def test_earlier_editions_replay_without_cross_record_data(self):
        for key, count in (("DM-001", 3), ("DM-002", 8)):
            with self.subTest(key=key):
                files = editions.build(key)
                self.assertEqual(len(files), 6)
                record = json.loads(files["hf/records.jsonl"])
                self.assertEqual(record["id"], key)
                controls = [json.loads(line) for line in files["hf/controls.jsonl"].splitlines()]
                self.assertEqual(len(controls), count)
                body = files[f"kaggle/{key}/replay.ipynb"]
                for doc in (files["hf/README.md"], body):
                    self.assertIn(editions.SINGLES[key].encode(), doc)
                    for other in editions.SINGLES.keys() - {key}:
                        self.assertNotIn(other.encode(), doc)
                env = {}
                with redirect_stdout(io.StringIO()):
                    for cell in json.loads(body)["cells"]:
                        if cell["cell_type"] == "code":
                            exec(cell["source"], env)
                results = env["rows"] + env.get("histories", [])
                self.assertEqual(len(results), count)
                for case, row in zip(controls, results, strict=True):
                    self.assertEqual(case["id"], key)
                    self.assertEqual(case["map_sha256"], record["map_sha256"])
                    self.assertEqual(case["reuse_action"], row.get("action", "NOT_SCORED"))
                    values = {**json.loads(case["input_json"]), **json.loads(case["observed_json"])}
                    self.assertEqual({k: values[k] for k in row if k != "action"},
                                     {k: v for k, v in row.items() if k != "action"})

    def test_standalone_edition_replays_only_dm003(self):
        files = editions.build("DM-003")
        self.assertEqual(len(files), 6)
        self.assertNotIn(b"DM-002", files["hf/records.jsonl"])
        self.assertEqual(json.loads(files["hf/records.jsonl"])["id"], "DM-003")
        rows = [json.loads(line) for line in files["hf/controls.jsonl"].splitlines()]
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(row["id"] == "DM-003" for row in rows))
        self.assertIn(b"SOLUCIENCE/deo-map-003", files["hf/README.md"])
        body = files["kaggle/DM-003/replay.ipynb"]
        self.assertIn(b"datasets/SOLUCIENCE/deo-map-003", body)
        env = {}
        with redirect_stdout(io.StringIO()):
            for cell in json.loads(body)["cells"]:
                if cell["cell_type"] == "code":
                    exec(cell["source"], env)
        self.assertEqual((env["direct_correct"], sum(env["missing"].values())), (48, 5))
        self.assertEqual(env["rows"], json.loads((editions.ROOT / "records/DM-003/map.json")
                         .read_text("utf-8"))["branch"]["expected"])
        with self.assertRaisesRegex(ValueError, "unknown standalone"):
            editions.build("DM-999")

    def test_single_publication_is_manual_and_bound_to_hub_digest(self):
        env = {"GITHUB_REPOSITORY": editions.REPO, "GITHUB_REF": "refs/heads/main",
               "DEO_PUBLISH": "single", "DEO_RECORD": "DM-003", "GITHUB_EVENT_NAME": "push"}
        with patch.object(publish.os, "environ", env):
            with self.assertRaisesRegex(ValueError, "manual"):
                publish.check_main()
            with (patch.object(publish, "build", return_value=self.files), patch.object(publish, "OUT", self.out),
                  patch.object(publish, "check_main"), patch.object(publish, "sync_kaggle") as sync,
                  self.assertRaisesRegex(ValueError, "Hub verification missing")):
                publish.publish("kaggle")
            sync.assert_not_called()
        api = Mock()
        api.get_config_value.return_value = publish.OWNER
        with self.assertRaisesRegex(ValueError, "wrong standalone"):
            publish.sync_kaggle(api, [self.folder], single="DM-003")
        folder = self.out / "kaggle/DM-003"
        slug = editions.read(folder / "kernel-metadata.json")["id"]
        api.kernels_list_with_response.return_value = NS(kernels=[NS(ref=slug, is_private=True)])
        with self.assertRaisesRegex(ValueError, "private notebook"):
            publish.sync_kaggle(api, [folder], single="DM-003")
        api.kernels_push.assert_not_called()

    def test_review_required(self):
        with patch.object(editions, "check", side_effect=ValueError("hold")) as review:
            with self.assertRaisesRegex(ValueError, "hold"):
                editions.build()
            review.assert_called_once_with(require_review=True)

    def test_off_by_default_and_stale_main(self):
        with patch.object(publish.os, "environ", {}), self.assertRaises(ValueError):
            publish.check_main()
        env = {"DEO_PUBLISH": "enabled", "GITHUB_REF": "refs/heads/main",
               "GITHUB_SHA": "a", "GITHUB_REPOSITORY": editions.REPO}
        with patch.object(publish.os, "environ", env), patch.object(publish, "git", side_effect=["a", "", "b refs/heads/main"]):
            with self.assertRaisesRegex(ValueError, "advanced"):
                publish.check_main()

    def test_block_kaggle_on_public_byte_mismatch(self):
        info = {"sha": "123", "private": False, "id": editions.REPO}
        with (patch.object(publish.os, "environ", {"DEO_PUBLISH": "enabled"}),
              patch.object(publish, "OUT", self.out), patch.object(publish, "check_main"),
              patch.object(publish, "build", return_value=self.files),
              patch.object(publish, "public_bytes", side_effect=[json.dumps(info).encode(), b"other"]),
              patch.object(publish, "sync_kaggle") as sync):
            with self.assertRaisesRegex(ValueError, "Hub mismatch"):
                publish.publish("kaggle")
            sync.assert_not_called()

    def test_hub_ownership_and_replay(self):
        api = Mock()
        api.whoami.return_value = {"name": "other"}
        with self.assertRaisesRegex(ValueError, "wrong Hugging Face"):
            publish.sync_hub(api, self.dataset)
        api.whoami.return_value = {"name": publish.OWNER}
        info = NS(id=editions.REPO, private=False, gated=False, sha="123",
                  siblings=[NS(rfilename=k) for k in self.dataset])
        api.dataset_info.return_value = info
        with patch.object(publish, "public_bytes", side_effect=lambda url: self.dataset[url.split("/")[-1]]):
            self.assertEqual(publish.sync_hub(api, self.dataset), "123")
        info.siblings.append(NS(rfilename="unexpected"))
        with self.assertRaisesRegex(ValueError, "unexpected files"):
            publish.sync_hub(api, self.dataset)
        api.create_commit.assert_not_called()

    def test_new_hub_only_includes_generated_files(self):
        from huggingface_hub.errors import RepositoryNotFoundError

        api = Mock()
        api.whoami.return_value = {"name": publish.OWNER}
        missing = NS(status_code=404, headers={}, request=Mock())
        api.dataset_info.side_effect = [RepositoryNotFoundError("absent", response=missing),
                                        NS(id=editions.REPO, private=False, gated=False, sha="abc", siblings=[])]
        api.create_commit.return_value.oid = "def"
        with patch.object(publish.os, "environ", {"GITHUB_SHA": "123"}), patch.object(publish, "check_main"):
            self.assertEqual(publish.sync_hub(api, self.dataset), "def")
        api.create_repo.assert_called_once_with(editions.DATASET, repo_type="dataset", private=False, exist_ok=False)
        args = api.create_commit.call_args.kwargs
        self.assertEqual(args["parent_commit"], "abc")
        self.assertEqual({op.path_in_repo: op.path_or_fileobj for op in args["operations"]}, self.dataset)

    def test_private_hub_is_pinned_and_requires_exact_bytes(self):
        api = Mock()
        api.whoami.return_value = {"name": "SOLUCIENCE"}
        info = NS(id="SOLUCIENCE/deo-map", private=True, gated=False, sha="abc",
                  siblings=[NS(rfilename=n) for n in self.dataset])
        api.dataset_info.return_value = info
        api.hf_hub_download.side_effect = lambda repo, name, **kw: self.out / "hf" / name
        self.assertEqual(publish.sync_hub(api, self.dataset, True), "abc")
        publish.check_private_hub(api, self.dataset, "abc")
        self.assertTrue(all(c.kwargs["revision"] == "abc" and c.kwargs["force_download"]
                            for c in api.hf_hub_download.call_args_list))
        with self.assertRaisesRegex(ValueError, "mismatch"):
            publish.check_private_hub(api, {"README.md": b"wrong"}, "abc")
        with self.assertRaisesRegex(ValueError, "revision changed"):
            publish.check_private_hub(api, self.dataset, "other")
        with self.assertRaisesRegex(ValueError, "visibility"):
            publish.sync_hub(api, self.dataset)
        info.private = False
        with self.assertRaisesRegex(ValueError, "visibility"):
            publish.sync_hub(api, self.dataset, True)
        api.create_commit.assert_not_called()

    def test_no_private_writes_on_push_or_missing_hub_verification(self):
        env = {"DEO_PUBLISH": "private", "GITHUB_REF": "refs/heads/main",
               "GITHUB_REPOSITORY": editions.REPO, "GITHUB_EVENT_NAME": "push"}
        with patch.object(publish.os, "environ", env):
            with self.assertRaisesRegex(ValueError, "manual"):
                publish.check_main()
            with (patch.object(publish, "OUT", self.out), patch.object(publish, "check_main"),
                  patch.object(publish, "build", return_value=self.files),
                  self.assertRaisesRegex(ValueError, "Hub verification")):
                publish.publish("kaggle")

    def test_private_trial_does_not_mutate_public_notebook(self):
        api = Mock()
        api.get_config_value.return_value = publish.OWNER
        def verify(client, folder, private):
            self.assertTrue(private)
            meta = editions.read(folder / "kernel-metadata.json")
            self.assertIs(meta["is_private"], True)
            self.assertRegex(meta["id"], r"^solucience/deo-map-trial-dm-001-[0-9a-f]{12}$")
            self.assertEqual(editions.read(folder / "replay.ipynb"), self.notebook)
        with patch.object(publish, "sync_notebook", side_effect=verify) as upload:
            publish.sync_kaggle(api, [self.folder], private=True)
            upload.assert_called_once()
        self.assertEqual(editions.read(self.folder / "kernel-metadata.json"), self.meta)

    def test_private_inventory_and_retry(self):
        api = Mock()
        api.get_config_value.return_value = "solucience"
        api.kernels_status.return_value.status.name = "COMPLETE"
        api.kernels_push.return_value = NS(error="", version_number=1)
        empty = NS(kernels=[], next_page_token="")
        api.kernels_list_with_response.return_value = empty
        with (patch.object(publish, "pull", return_value=publish.sources(self.notebook)) as pull,
              patch.object(publish, "check_main"), patch.object(publish, "report")):
            publish.sync_kaggle(api, [self.folder], private=True)
            slug = pull.call_args.args[1]
            pull.assert_called_once_with(api, slug, True)
            entry = NS(ref=slug, is_private=True)
            found = NS(kernels=[entry], next_page_token="")
            api.kernels_list_with_response.side_effect = [NS(kernels=[], next_page_token="more"), found]
            publish.sync_kaggle(api, [self.folder], private=True)
            api.kernels_list_with_response.assert_called_with(mine=True, page_size=100, page_token="more")
            api.kernels_list_with_response.side_effect = None
            api.kernels_list_with_response.return_value = found
            pull.return_value = [("markdown", "other")]
            with self.assertRaisesRegex(ValueError, "refusing"):
                publish.sync_kaggle(api, [self.folder], private=True)
            entry.is_private = False
            with self.assertRaisesRegex(ValueError, "not private"):
                publish.sync_kaggle(api, [self.folder], private=True)
            api.kernels_list_with_response.side_effect = PermissionError
            with self.assertRaises(PermissionError):
                publish.sync_kaggle(api, [self.folder], private=True)
            api.kernels_push.assert_called_once()

    def test_kaggle_new_then_retry(self):
        from requests.exceptions import HTTPError

        api = Mock()
        api.get_config_value.return_value = publish.OWNER
        api.kernels_status.return_value.status.name = "COMPLETE"
        api.kernels_push.return_value = NS(error="", version_number=1)

        def download(slug, path, metadata):
            if not api.kernels_push.called:
                raise HTTPError(response=NS(status_code=404))
            self.assertTrue(metadata)
            self.assertEqual(slug, self.meta["id"])
            Path(path).write_text(json.dumps(self.notebook), encoding="utf-8")
            Path(path).with_name("kernel-metadata.json").write_text(json.dumps(self.meta), encoding="utf-8")

        api.kernels_pull.side_effect = download
        with patch.object(publish, "check_main"), patch.object(publish, "report"):
            publish.sync_kaggle(api, [self.folder])
            api.kernels_status.assert_called_once_with(self.meta["id"] + "/1")
            publish.sync_kaggle(api, [self.folder])
        api.kernels_push.assert_called_once()

    def test_kaggle_denied_foreign_or_failed(self):
        from requests.exceptions import HTTPError

        api = Mock()
        api.get_config_value.return_value = "other"
        with self.assertRaisesRegex(ValueError, "wrong Kaggle"):
            publish.sync_kaggle(api, [self.folder])
        api.kernels_pull.side_effect = HTTPError(response=NS(status_code=403))
        with self.assertRaises(HTTPError):
            publish.sync_notebook(api, self.folder)
        with patch.object(publish, "pull", return_value=[("markdown", "other")]):
            with self.assertRaisesRegex(ValueError, "unrelated"):
                publish.sync_notebook(api, self.folder)
        api.kernels_status.return_value.status.name = "ERROR"
        with patch.object(publish, "pull", return_value=publish.sources(self.notebook)):
            with self.assertRaisesRegex(ValueError, "ERROR"):
                publish.sync_notebook(api, self.folder)
        api.kernels_push.assert_not_called()
