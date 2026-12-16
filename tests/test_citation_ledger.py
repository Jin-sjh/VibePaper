import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
from test_skeleton import load  # noqa: E402

CIT = ROOT / "skills" / "vp-citation-check" / "scripts" / "citations.py"
LED = ROOT / "skills" / "vp-ai-ledger" / "scripts" / "ledger.py"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def run(script, *args, cwd=None):
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=cwd)


REC = {"title": "Deep learning", "authors": ["LeCun", "Bengio", "Hinton"], "year": "2015", "doi": "10.1038/nature14539", "notices": [], "source": "crossref"}


def entry(**kw):
    base = {"key": "k", "title": "Deep learning", "authors": ["LeCun, Yann", "Bengio, Yoshua"], "year": "2015", "doi": "10.1038/nature14539", "arxiv": ""}
    base.update(kw)
    return base


def got(**kw):
    base = {"id_record": None, "id_checked": False, "doi_registered": None, "search": [], "answered": [], "failed": []}
    base.update(kw)
    return base


class ClassifyTests(unittest.TestCase):
    def setUp(self):
        self.m = load(CIT)

    def status(self, e, g):
        return self.m.classify(e, g)[0]

    def test_matching_record_is_verified(self):
        self.assertEqual(self.status(entry(), got(id_record=REC, id_checked=True)), "verified")

    def test_unrelated_record_is_identifier_hijacking(self):
        self.assertEqual(self.status(entry(title="Attention is all you need"), got(id_record=REC, id_checked=True)), "IH")

    def test_wrong_year_and_author_are_pac(self):
        self.assertEqual(self.status(entry(year="2019"), got(id_record=REC, id_checked=True)), "PAC")
        self.assertEqual(self.status(entry(authors=["Smith, John"]), got(id_record=REC, id_checked=True)), "PAC")

    def test_off_by_one_year_is_noted_not_failed(self):
        status, detail, _ = self.m.classify(entry(year="2016"), got(id_record=REC, id_checked=True))
        self.assertEqual(status, "verified")
        self.assertIn("online versus print", detail)

    def test_et_al_checks_only_first_author(self):
        e = entry(authors=["LeCun, Yann", "others"])
        self.assertEqual(self.status(e, got(id_record=REC, id_checked=True)), "verified")

    def test_unregistered_doi_is_id_invalid_not_fabrication(self):
        status, detail, _ = self.m.classify(entry(), got(id_checked=True, doi_registered=False, answered=["crossref", "doi.org"]))
        self.assertEqual(status, "ID_INVALID")
        self.assertIn("undetermined", detail)

    def test_bad_doi_with_existing_title_is_pac(self):
        self.assertEqual(self.status(entry(), got(id_checked=True, doi_registered=False, search=[REC])), "PAC")

    def test_not_found_needs_two_answering_sources(self):
        e = entry(doi="", arxiv="")
        self.assertEqual(self.status(e, got(answered=["crossref", "arxiv"])), "NOT_FOUND")
        self.assertEqual(self.status(e, got(answered=["crossref"], failed=["arxiv"])), "unverified")
        self.assertEqual(self.status(e, got(failed=["crossref", "arxiv"])), "unverified")

    def test_title_search_match_verifies(self):
        self.assertEqual(self.status(entry(doi=""), got(search=[REC], answered=["crossref"])), "verified")

    def test_placeholder(self):
        self.assertEqual(self.status(entry(title="[CITATION NEEDED]", doi=""), got()), "PH")

    def test_no_title_no_id_is_unverified(self):
        self.assertEqual(self.status(entry(title="", doi="", authors=[], year=""), got()), "unverified")

    def test_retraction_is_flagged(self):
        rec = dict(REC, notices=[{"type": "retraction"}])
        status, _, retraction = self.m.classify(entry(), got(id_record=rec, id_checked=True))
        self.assertEqual((status, retraction), ("verified", "flagged"))

    def test_fetch_with_fake_fetcher_handles_missing_doi(self):
        def fetcher(url):
            if "api.crossref.org/works/" in url and "query" not in url:
                return 404, ""
            if "datacite" in url:
                return 404, ""
            if "doi.org/api/handles" in url:
                return 404, ""
            if "query.bibliographic" in url:
                return 200, json.dumps({"message": {"items": []}})
            return 200, ""
        g = self.m.fetch(entry(), fetcher=fetcher)
        self.assertIs(g["doi_registered"], False)
        self.assertEqual(self.m.classify(entry(), g)[0], "ID_INVALID")

    def test_fetch_network_error_never_becomes_invalid(self):
        g = self.m.fetch(entry(), fetcher=lambda url: (None, ""))
        self.assertNotEqual(self.m.classify(entry(), g)[0], "ID_INVALID")


class GateTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.cwd = Path(self.dir.name)
        self.file = ".vp/state/citations.json"

    def sh(self, *args):
        return run(CIT, *args, cwd=self.cwd)

    def test_unverified_blocks_and_offline_never_passes(self):
        self.sh("add", "--key", "a", "--title", "Deep learning", "--author", "LeCun, Yann", "--year", "2015", "--doi", "10.1038/nature14539")
        self.sh("lookup", "--offline")
        r = self.sh("gate")
        self.assertEqual(r.returncode, 1)
        self.assertIn("unverified", r.stdout)

    def test_import_bib(self):
        (self.cwd / "r.bib").write_text("@article{lecun2015,\n  title={Deep {L}earning},\n  author={LeCun, Yann and Bengio, Yoshua},\n  year={2015},\n  doi={10.1038/nature14539}\n}\n@misc{x,\n  title={Foo}\n}\n", encoding="utf-8")
        r = self.sh("import-bib", "r.bib")
        self.assertIn("added 2", r.stdout)
        data = json.loads((self.cwd / self.file).read_text(encoding="utf-8"))
        self.assertEqual(data["entries"][0]["title"], "Deep Learning")
        self.assertEqual(data["entries"][0]["authors"], ["LeCun, Yann", "Bengio, Yoshua"])

    def test_human_confirmed_needs_matching_evidence(self):
        self.sh("add", "--key", "zh", "--title", "基于深度学习的缺陷检测研究", "--author", "张伟", "--year", "2020")
        (self.cwd / "wrong.txt").write_text("另一篇论文 李四 2018", encoding="utf-8")
        r = self.sh("confirm", "zh", "--evidence", "wrong.txt", "--by", "user")
        self.assertEqual(r.returncode, 1)
        self.assertIn("title", r.stdout)
        (self.cwd / "right.txt").write_text("基于深度学习的缺陷检测研究\n张伟\n2020 年 6 月", encoding="utf-8")
        self.assertNotEqual(self.sh("confirm", "zh", "--evidence", "right.txt").returncode, 0)  # needs --by user
        r = self.sh("confirm", "zh", "--evidence", "right.txt", "--by", "user")
        self.assertEqual(r.returncode, 0, r.stdout)
        g = self.sh("gate")
        self.assertEqual(g.returncode, 0, g.stdout)
        self.assertIn("human-confirmed list: ['zh']", g.stdout)

    def test_tampered_human_confirmed_record_fails_gate(self):
        self.sh("add", "--key", "zh", "--title", "基于深度学习的缺陷检测研究", "--author", "张伟", "--year", "2020")
        path = self.cwd / self.file
        data = json.loads(path.read_text(encoding="utf-8"))
        data["entries"][0].update(status="human-confirmed", confirmed_by="agent", confirmed_on="2026-12-07", evidence_file="nope.pdf")
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        r = self.sh("gate")
        self.assertEqual(r.returncode, 1)
        self.assertIn("confirmed_by user", r.stdout)
        self.assertIn("evidence file missing", r.stdout)

    def test_retracted_entry_fails_gate(self):
        self.sh("add", "--key", "a", "--title", "T", "--author", "A, B", "--year", "2015")
        path = self.cwd / self.file
        data = json.loads(path.read_text(encoding="utf-8"))
        data["entries"][0].update(status="verified", retraction="flagged")
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertIn("RETRACTED", self.sh("gate").stdout)

    def test_reconcile(self):
        self.sh("add", "--key", "a", "--title", "T", "--number", "1")
        self.sh("add", "--key", "b", "--title", "U", "--number", "2")
        (self.cwd / "t.txt").write_text("如 [1] 所示，也见 [2-4]。\\cite{zzz}", encoding="utf-8")
        r = self.sh("reconcile", "t.txt")
        self.assertEqual(r.returncode, 1)
        self.assertIn("marker [3] has no entry", r.stdout)
        self.assertIn("zzz", r.stdout)

    def test_reconcile_reads_latex_mirror_markers(self):
        self.sh("add", "--key", "a", "--title", "T")
        (self.cwd / "m.md").write_text("见 [引:a]，另见 [引:a, missing]。", encoding="utf-8")
        r = self.sh("reconcile", "m.md")
        self.assertEqual(r.returncode, 1)
        self.assertIn("missing", r.stdout)

    def test_reconcile_without_any_marker_is_not_a_pass(self):
        self.sh("add", "--key", "a", "--title", "T")
        (self.cwd / "n.txt").write_text("这段文字没有任何引用标记。", encoding="utf-8")
        r = self.sh("reconcile", "n.txt")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no citation marker", r.stdout)

    def test_surname_folds_tex_and_unicode_accents(self):
        m = load(CIT)
        self.assertEqual(m.surname('Sch{\\"u}tze, Hinrich'), m.surname("Hinrich Schütze"))
        self.assertEqual(m.surname("Erd{\\H{o}}s, Paul"), m.surname("Paul Erdős"))
        self.assertEqual(m.norm("Stra{\\ss}e"), m.norm("Straße"))

    def test_report_lists_manual_entries_separately(self):
        m = load(CIT)
        text = m.report({"entries": [{"key": "a", "status": "verified", "retraction": "not_flagged", "detail": "ok"},
                                      {"key": "b", "status": "human-confirmed", "retraction": "unknown", "detail": "d", "evidence_file": "b.pdf", "confirmed_on": "2026-12-07"}]})
        self.assertIn("人工确认条目：1 条", text)
        self.assertIn("- b（证据文件 b.pdf", text)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.cwd = Path(self.dir.name)

    def sh(self, *args):
        return run(LED, *args, cwd=self.cwd)

    def add(self, touches="none", **kw):
        args = {"task": "ch3", "kind": "rewrite", "where": "第 3 章 3.2 节", "tool": "助手", "what": "改写论证顺序", "touches": touches}
        args.update(kw)
        flat = []
        for k, v in args.items():
            flat += [f"--{k}", v]
        return self.sh("add", *flat)

    def test_add_requires_explicit_touches(self):
        r = self.add(touches="")
        self.assertEqual(r.returncode, 1)
        self.assertIn("touches", r.stdout)
        self.assertEqual(self.add().returncode, 0)

    def test_bad_kind_is_rejected(self):
        self.assertEqual(self.add(kind="magic").returncode, 1)

    def test_risky_entry_needs_user_review(self):
        self.add(touches="numbers,claims")
        r = self.sh("gate")
        self.assertEqual(r.returncode, 1)
        self.assertIn("AI-001", r.stdout)
        self.assertNotEqual(self.sh("review", "AI-001").returncode, 0)
        self.assertEqual(self.sh("review", "AI-001", "--by", "user").returncode, 0)
        self.assertEqual(self.sh("gate").returncode, 0)

    def test_unreviewed_safe_entry_only_warns(self):
        self.add()
        r = self.sh("gate")
        self.assertEqual(r.returncode, 0)
        self.assertIn("WARN", r.stdout)

    def test_task_is_optional_and_recorded_as_small_fix(self):
        r = self.sh("add", "--kind", "language", "--where", "摘要", "--tool", "x", "--what", "润色", "--touches", "none")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads((self.cwd / ".vp" / "state" / "ai-ledger.json").read_text(encoding="utf-8"))
        self.assertEqual(data["entries"][-1]["task"], "小问题")
        self.assertNotEqual(self.sh("add", "--none").returncode, 0)

    def test_every_started_task_needs_an_entry(self):
        tdir = self.cwd / ".vp" / "tasks" / "ch3"
        tdir.mkdir(parents=True)
        (tdir / "task.json").write_text(json.dumps({"name": "ch3", "stages": {"3": {}}}), encoding="utf-8")
        r = self.sh("gate", "--tasks")
        self.assertEqual(r.returncode, 1)
        self.assertIn("task ch3", r.stdout)
        self.assertEqual(self.sh("add", "--none", "--task", "ch3").returncode, 0)
        self.assertEqual(self.sh("gate", "--tasks").returncode, 0)

    def test_archived_tasks_are_checked_too(self):
        tdir = self.cwd / ".vp" / "tasks" / "archive" / "2026-12-07-old"
        tdir.mkdir(parents=True)
        (tdir / "task.json").write_text(json.dumps({"name": "old", "stages": {"3": {}}}), encoding="utf-8")
        self.assertEqual(self.sh("gate", "--tasks").returncode, 1)

    def test_disclosure_is_a_draft_with_only_logged_facts(self):
        self.add(touches="citations", kind="language", where="摘要")
        text = self.sh("disclosure").stdout
        self.assertIn("草稿", text)
        self.assertIn("Agent 不替作者声明", text)
        self.assertIn("摘要", text)
        self.assertIn("待作者确认", text)
        self.assertIn("citations", text)

    def test_disclosure_with_no_entries_does_not_assert_for_the_user(self):
        text = self.sh("disclosure").stdout
        self.assertIn("作者确认后保留", text)


if __name__ == "__main__":
    unittest.main()
