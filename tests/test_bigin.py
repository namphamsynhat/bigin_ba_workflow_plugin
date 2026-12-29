"""Tests for bin/bigin. Run: python3 -m unittest discover tests"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

BIGIN = Path(__file__).resolve().parent.parent / "bin" / "bigin"


class VaultCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self.tmp.name).resolve()
        self.run_ok("init")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, *args, stdin=None):
        env = {**os.environ, "BIGIN_ESTIMATE": str(self.vault / "no-rate.md"), **getattr(self, "env", {})}
        return subprocess.run([sys.executable, str(BIGIN), *args], cwd=self.vault,
                              input=stdin, capture_output=True, text=True, env=env)

    def run_ok(self, *args):
        result = self.run_cmd(*args)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def new(self, *args):
        """Create a file; return its path."""
        return self.vault / self.run_ok("new", *args).split(maxsplit=1)[1].strip()

    def edit(self, path, old, new):
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))

    def add_signal(self, note, row):
        self.edit(note, "|---|------|--------|-------|---------|--------|----------|",
                  "|---|------|--------|-------|---------|--------|----------|\n" + row)

    def test_init_is_safe_to_repeat(self):
        (self.vault / "bigin.md").write_text("---\ntype: config\nclient: Acme\n---\n")
        self.run_ok("init")
        self.assertIn("Acme", (self.vault / "bigin.md").read_text())
        self.assertTrue((self.vault / "INDEX.md").exists())

    def test_tools_lists_each_converter_with_its_install_command(self):
        out = self.run_ok("tools")
        for name in ("markitdown", "pdftotext", "docling"):
            line = next(l for l in out.splitlines() if f" {name} " in l)
            self.assertTrue(line.startswith("ok") or "install: " in line, line)
        self.assertIn("of 3 installed", out)

    def test_new_gives_the_next_id(self):
        self.new("feature", "Slot Booking")
        first = self.new("uc", "Book a slot", "--feature", "slot-booking")
        second = self.new("uc", "Cancel a booking", "--feature", "slot-booking")
        self.assertEqual(first.name, "UC-001-book-a-slot.md")
        self.assertEqual(second.name, "UC-002-cancel-a-booking.md")
        self.assertIn("feature: slot-booking", first.read_text())
        self.assertNotIn("{{", first.read_text())

    def test_client_profile_is_created_by_name(self):
        profile = self.new("client", "Anna Trần")
        self.assertEqual(profile.relative_to(self.vault).as_posix(), "04-clients/anna-tran.md")
        self.assertIn("# Client view — Anna Trần", profile.read_text())
        self.assertNotIn("ERROR", self.run_ok("check"))

    def test_new_refuses_an_unknown_feature(self):
        self.assertEqual(self.run_cmd("new", "uc", "X", "--feature", "nope").returncode, 2)

    def test_story_lands_in_its_epic_folder(self):
        self.new("feature", "Slot Booking")
        epic = self.new("ep", "Members book online", "--feature", "slot-booking")
        story = self.new("us", "Book a free slot", "--epic", "EP-001")
        self.assertEqual(story.parent, epic.parent)
        self.assertIn("feature: slot-booking", story.read_text())

    def test_fresh_templates_pass_the_check(self):
        self.new("feature", "Slot Booking")
        self.new("int", "Kickoff call")
        self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.new("br", "No double booking", "--feature", "slot-booking")
        self.new("entity", "Booking")
        self.new("ux", "Slot Booking", "--feature", "slot-booking")
        self.new("ep", "Members book online", "--feature", "slot-booking")
        self.new("us", "Book a free slot", "--epic", "EP-001")
        out = self.run_ok("check")
        self.assertNotIn("ERROR", out)

    def test_check_finds_broken_link_and_bad_status(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "status: draft", "status: finished")
        self.edit(uc, "## Rules", "## Rules\nSee BR-009.")
        result = self.run_cmd("check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("BR-009, which does not exist", result.stdout)
        self.assertIn("status 'finished'", result.stdout)

    def test_approve_needs_no_open_question(self):
        self.new("feature", "Slot Booking")
        self.new("int", "Kickoff call")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "sources: []", "sources: [INT-001]")
        self.edit(uc, "## Open questions", "## Open questions\n- [ ] Q: Can a member book twice a day? (owner: client)\n  A:")
        self.assertEqual(self.run_cmd("approve", "UC-001", "--by", "An").returncode, 1)
        self.assertIn("[client] Can a member book twice a day?", self.run_ok("questions"))
        self.edit(uc, "- [ ] Q:", "- [x] Q:")
        self.run_ok("approve", "UC-001", "--by", "An")
        text = uc.read_text()
        self.assertIn("status: approved", text)
        self.assertIn("approved_version: 1", text)
        self.assertIn("approved by An", text)
        self.run_ok("check")

    def test_answer_waits_until_it_is_applied(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "sources: []", "sources: [INT-001]")
        self.new("int", "Kickoff")
        self.edit(uc, "## Open questions\n", "## Open questions\n\n- [ ] Q: Can a slot be shared? (owner: client)\n  A:\n")
        self.assertIn("client: 1 in UC-001", self.run_ok("status"))
        self.edit(uc, "  A:\n", "  A: No (Anna, 2026-01-05)\n")  # answered, box not ticked
        status = self.run_ok("status")
        self.assertIn("UC-001: 1 answer(s)", status)
        self.assertNotIn("approve", status)
        self.assertNotEqual(self.run_cmd("approve", "UC-001", "--by", "Nam").returncode, 0)
        self.edit(uc, "- [ ] Q: Can", "- [x] Q: Can")
        self.edit(uc, "2026-01-05)\n", "2026-01-05) (applied v2)\n")
        self.run_ok("approve", "UC-001", "--by", "Nam")

    def test_feature_question_holds_the_use_cases_it_names(self):
        feature = self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.new("uc", "Cancel a booking", "--feature", "slot-booking")
        self.new("int", "Kickoff")
        self.edit(uc, "sources: []", "sources: [INT-001]")
        self.edit(feature, "## Open questions\n",
                  "## Open questions\n\n- [ ] Q: Which time zone do slots use? (owner: client) (ref: UC-001)\n  A:\n")
        blocked = self.run_cmd("approve", "UC-001", "--by", "Nam")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("in slot-booking", blocked.stderr)
        status = self.run_ok("status")
        self.assertNotIn("UC-001", status.split("approve")[1])
        self.assertIn("slot-booking: 1 — UC-002", status.split("approve")[1])
        self.assertIn("holds: UC-001", self.run_ok("questions", "--feature", "UC-001"))
        # one answer on the feature page frees the use case
        self.edit(feature, "(ref: UC-001)\n  A:\n", "(ref: UC-001)\n  A: UTC (Anna) (applied)\n")
        self.edit(feature, "- [ ] Q: Which", "- [x] Q: Which")
        self.run_ok("approve", "UC-001", "--by", "Nam")

    def test_proposal_to_confirm_warns_and_only_stops_stories(self):
        self.new("feature", "Slot Booking")
        self.new("int", "Kickoff")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "sources: []", "sources: [INT-001]")
        self.edit(uc, "## Open questions\n", "## Open questions\n\n- [ ] Q: We plan to let a member book "
                  "one slot a day, because the gym is small. Is that right? (owner: client) (confirm)\n  A:\n")
        status = json.loads(self.run_ok("status", "--json"))
        self.assertEqual(status["answer"], [])
        self.assertEqual(status["confirm"], ["client: 1 in UC-001"])
        self.assertEqual(status["approve"], ["slot-booking: 1 — UC-001"])
        self.assertIn("[client, confirm] We plan", self.run_ok("questions", "--kind", "confirm"))
        self.assertNotIn("We plan", self.run_ok("questions", "--kind", "ask"))
        # a person may approve the use case; the design may go on
        self.assertIn("not confirmed by the client yet", self.run_ok("approve", "UC-001", "--by", "Nam"))
        self.run_ok("check")
        status = json.loads(self.run_ok("status", "--json"))
        self.assertEqual(len(status["design"]), 1)
        self.assertEqual(status["stories"], [])
        ux = self.new("ux", "Slot Booking", "--feature", "slot-booking")
        self.edit(ux, "built_from: []", "built_from: [UC-001@1]")
        self.run_ok("approve", "UX-001", "--by", "Nam")
        # stories wait
        self.new("ep", "Members book online", "--feature", "slot-booking")
        story = self.new("us", "Book a free slot", "--epic", "EP-001")
        self.edit(story, "built_from: []", "built_from: [UC-001@1]")
        self.assertIn("has a proposal the client has not confirmed", self.run_cmd("check").stdout)
        self.assertNotEqual(self.run_cmd("approve", "US-001", "--by", "Nam").returncode, 0)
        # the client says yes: the stories are free
        self.edit(uc, "(confirm)\n  A:\n", "(confirm)\n  A: Yes (Anna, 2026-01-05) (applied)\n")
        self.run_ok("check")
        self.assertEqual(len(json.loads(self.run_ok("status", "--json"))["stories"]), 0)
        self.run_ok("approve", "US-001", "--by", "Nam")

    def test_build_pack_holds_approved_use_cases_and_goes_stale(self):
        self.new("feature", "Slot Booking")
        self.new("int", "Kickoff")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        other = self.new("uc", "Cancel a booking", "--feature", "slot-booking")
        rule = self.new("br", "One slot a day", "--feature", "slot-booking")
        for f in (uc, other, rule):
            self.edit(f, "sources: []", "sources: [INT-001]")
        self.edit(uc, "rules: []", "rules: [BR-001]")
        self.edit(uc, "## Open questions\n", "- A1: A slot lasts one hour — why: the usual length (S1) (owner: client)\n\n"
                  "## Open questions\n\n- [ ] Q: We plan to allow one slot a day. Is that right? (owner: client) (confirm)\n  A:\n")
        self.assertNotEqual(self.run_cmd("pack", "slot-booking").returncode, 0)  # nothing approved yet
        self.run_ok("approve", "UC-001", "--by", "Nam")
        code = Path(self.tmp.name) / ".." / (Path(self.tmp.name).name + "-code")
        out = self.run_ok("pack", "slot-booking", "--to", str(code))
        self.assertIn("1 use case(s), 1 rule(s), 1 proposal(s) not confirmed, 1 assumption(s)", out)
        self.assertIn("left out: UC-002", out)
        pack = self.vault / "05-handoff" / "slot-booking"
        self.assertIn("UC-001 Book a slot", (pack / "use-cases.md").read_text())
        self.assertIn("a person has not approved this yet", (pack / "use-cases.md").read_text())
        self.assertNotIn("Cancel a booking", (pack / "use-cases.md").read_text())
        items = (pack / "open-items.md").read_text()
        self.assertIn("We plan to allow one slot a day", items)
        self.assertIn("UC-001 A1 [client]: A slot lasts one hour", items)
        self.assertIn("built_from: [UC-001@1, BR-001@1]", (pack / "README.md").read_text())
        self.assertTrue((code.resolve() / "slot-booking" / "brief.md").exists())
        import shutil
        shutil.rmtree(code.resolve())
        self.run_ok("check")
        self.edit(rule, "\nversion: 1", "\nversion: 2")
        self.assertIn("build pack slot-booking holds BR-001@1", self.run_ok("status"))

    def test_review_card_shows_only_what_a_person_must_read(self):
        self.new("feature", "Slot Booking")
        self.new("int", "Kickoff")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "sources: []", "sources: [INT-001]")
        self.edit(uc, "## Summary\n", "## Summary\n\nA member picks a free slot and books it.\n")
        self.edit(uc, "| S1 | | | |", "| S1 | Picks a slot | Shows it | INT-001 #1 |\n| S2 | Confirms | Books it | assumed A1 |")
        self.edit(uc, "## Open questions\n", "- A1: A slot lasts one hour — why: the usual length (S2) (owner: client)\n\n"
                  "## Open questions\n\n- [ ] Q: May a member book for a guest? (owner: client)\n"
                  "  Options: a) No (recommended) · b) Yes, one guest\n  A:\n")
        card = self.run_ok("card", "UC-001")
        self.assertIn("A member picks a free slot", card)
        self.assertIn("options: a) No (recommended)", card)
        self.assertIn("A1 [client] A slot lasts one hour", card)
        self.assertIn("Steps: 2, not shown here. 1 name a source note", card)
        self.assertIn("no source at all - read these: S2", card)
        self.assertNotIn("Picks a slot", card)
        self.assertIn("options: a) No", self.run_ok("questions"))
        self.assertIn("UC-001 Book a slot [use-case, v1, held] 1 question(s), 1 assumption(s)", self.run_ok("card", "slot-booking"))
        # the answer sits under the Options line
        self.edit(uc, "one guest\n  A:\n", "one guest\n  A: a (Nam, 2026-01-05) (applied v2)\n")
        self.edit(uc, "\nversion: 1", "\nversion: 2")
        self.edit(uc, "- v1 (", "- v2 (2026-01-05) — no guests\n- v1 (")
        self.run_ok("approve", "UC-001", "--by", "Nam")
        self.edit(uc, "\nversion: 2", "\nversion: 3")
        self.edit(uc, "status: approved", "status: draft")
        self.edit(uc, "- v2 (", "- v3 (2026-01-06) — slot length is now 30 minutes\n- v2 (")
        card = self.run_ok("card", "UC-001")
        self.assertIn("Changed since version 2", card)
        self.assertIn("slot length is now 30 minutes", card)
        self.assertNotIn("no guests", card)

    def test_same_question_in_two_files_is_reported(self):
        feature = self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        q = "- [ ] Q: Can two students share one booked slot in the same room? (owner: client)\n  A:\n"
        self.edit(feature, "## Open questions\n", "## Open questions\n\n" + q)
        self.edit(uc, "## Open questions\n", "## Open questions\n\n" + q)
        self.assertIn("same question is also open in", self.run_cmd("check").stdout)
        self.edit(uc, "(owner: client)\n  A:\n", "(owner: client)\n  A: No (Anna) (applied v2)\n")
        self.edit(uc, "- [ ] Q:", "- [x] Q:")
        out = self.run_cmd("check").stdout
        self.assertIn("same question is already answered in UC-001", out)

    def test_a_copy_that_points_at_the_question_clears_the_warning(self):
        feature = self.new("feature", "Slot Booking")
        first = self.new("uc", "Book a slot", "--feature", "slot-booking")
        second = self.new("uc", "Cancel a booking", "--feature", "slot-booking")
        q = "- [ ] Q: Can two students share one booked slot in the same room? (owner: client)\n  A:\n"
        for path in (feature, first, second):
            self.edit(path, "## Open questions\n", "## Open questions\n\n" + q)
        out = self.run_cmd("check").stdout
        # every copy is sent to the same file, so two writers cannot point their copies at each other
        self.assertEqual(out.count("keep it in slot-booking, and close this one with 'A: see slot-booking"), 2)
        self.assertNotIn("features/slot-booking.md: same question", out)
        closed = q.replace("[ ]", "[x]").replace("A:\n", "A: see slot-booking (applied)\n")
        self.edit(first, q, closed)
        self.edit(second, q, closed)
        out = self.run_cmd("check").stdout
        self.assertNotIn("same question", out)
        self.assertNotIn("does not hold this question", out)
        self.assertIn("Can two students share", self.run_ok("questions"))

    def test_copies_that_point_at_each_other_are_reported(self):
        self.new("feature", "Slot Booking")
        first = self.new("uc", "Book a slot", "--feature", "slot-booking")
        second = self.new("uc", "Cancel a booking", "--feature", "slot-booking")
        q = "- [x] Q: Can two students share one booked slot in the same room? (owner: client)\n  A: see {} (applied)\n"
        self.edit(first, "## Open questions\n", "## Open questions\n\n" + q.format("UC-002"))
        self.edit(second, "## Open questions\n", "## Open questions\n\n" + q.format("UC-001"))
        out = self.run_cmd("check").stdout
        self.assertEqual(out.count("does not hold this question"), 2)

    def test_source_file_is_copied_not_retyped(self):
        src = self.vault / "call.txt"
        src.write_text("Anna: see UC-999\n## Signals\n- [ ] Q: not ours\n")
        out = self.run_ok("new", "int", "Client call", "--file", str(src))
        note = self.vault / out.splitlines()[-1].split(maxsplit=1)[1]
        copy = self.vault / "00-inbox" / "files" / "INT-001-call.txt"
        self.assertEqual(copy.read_bytes(), src.read_bytes())
        self.assertIn("### SRC-1 · file · call.txt", note.read_text())
        src.write_text("second file\n")
        self.assertIn("SRC-2", self.run_ok("attach", "INT-001", str(src)))
        self.assertTrue((self.vault / "00-inbox" / "files" / "INT-001-call-2.txt").exists())
        self.run_ok("check")

    def test_quote_must_be_in_the_source(self):
        self.new("feature", "Slot Booking")
        note = self.new("int", "Pasted note")
        self.edit(note, "## Signals", "### SRC-1 · note · Anna\n\nWe need to book a slot, “fast”.\n\n## Signals")
        self.add_signal(note, '| 1 | requirement | Book a slot | SRC-1: "need to book ... fast" | slot-booking | new | |')
        self.assertNotIn("quote", self.run_ok("check"))
        self.add_signal(note, '| 2 | requirement | Pay online | SRC-1: "we want online payment" | slot-booking | new | |')
        self.assertIn("1 signal(s) whose quote is not in the source, word for word: #2", self.run_ok("check"))

    def test_assumptions_are_listed_and_too_many_questions_warn(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "## Open questions\n", "- A1: A slot lasts 30 minutes — why: the old sheet uses 30 (S1) (owner: client)\n"
                  "- A2: Rejected — slots are per room (Anna, 2026-01-05)\n\n## Open questions\n")
        out = self.run_ok("assumptions", "--owner", "client")
        self.assertIn("A slot lasts 30 minutes", out)
        self.assertIn("1 assumption(s)", out)
        self.edit(uc, "(S1) (owner: client)", "(S1) (owner: client) (risk: high)")
        self.assertIn("[client, costly if wrong] A slot lasts 30 minutes — why: the old sheet uses 30 (S1)  (UC-001 A1)",
                      self.run_ok("assumptions"))
        card = self.run_ok("card", "UC-001")
        self.assertIn("costly if wrong (1) - decide each one before you approve", card)
        self.assertNotIn("risk: high", card)

    def test_a_feature_asks_at_most_five_questions_at_one_time(self):
        feature = self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        other = self.new("uc", "Cancel a booking", "--feature", "slot-booking")
        topics = ["refund rules", "guest passes", "late arrival", "room size", "waiting list", "opening hours", "trainer leave"]
        ask = ["- [ ] Q: What happens with {}? (owner: {})\n  A:\n".format(t, o)
               for t, o in zip(topics, ["client", "team", "dev", "client", "team", "client", "client"])]
        self.edit(uc, "## Open questions\n", "## Open questions\n\n" + "".join(ask[:3]))
        self.edit(other, "## Open questions\n", "## Open questions\n\n" + "".join(ask[3:5]))
        self.assertNotIn("open questions in", self.run_ok("check"))  # five, over three owners and two files
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["trim"], [])
        self.edit(feature, "## Open questions\n", "## Open questions\n\n" + ask[5])
        self.assertIn("features/slot-booking.md: 6 open questions in this feature (at most 5", self.run_ok("check"))
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["trim"], ["slot-booking: 6 open questions, at most 5"])
        # a proposal is not counted: turning a question into one brings the feature back under
        self.edit(feature, "(owner: client)\n", "(owner: client) (confirm)\n")
        self.assertNotIn("open questions in", self.run_ok("check"))
        # must-ask questions are never cut: six of them are allowed, a seventh ordinary one is not
        self.edit(feature, "(owner: client) (confirm)\n", "(owner: client) (must)\n")
        for path in (uc, other):
            path.write_text(path.read_text().replace(")\n  A:\n", ") (must)\n  A:\n"))
        self.assertNotIn("open questions in", self.run_ok("check"))
        self.edit(uc, "## Open questions\n", "## Open questions\n\n" + ask[6])
        self.assertIn("7 open questions in this feature (at most 5 at one time; 6 marked must)", self.run_ok("check"))
        listed = self.run_ok("questions")
        self.assertIn("[client, must] What happens with refund rules?  (UC-001", listed)
        self.assertLess(listed.index("opening hours"), listed.index("trainer leave"))  # must-ask first

    def test_questions_in_other_words_are_offered_as_candidates(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        ux = self.new("ux", "Slot Booking", "--feature", "slot-booking")
        self.edit(uc, "## Open questions\n", "## Open questions\n\n- [ ] Q: Can a member cancel a booked slot "
                  "after the session has started? (owner: client)\n  A:\n- [ ] Q: Which time zone do slots use? (owner: client)\n  A:\n")
        self.edit(ux, "## Open questions\n", "## Open questions\n\n- [ ] Q: Is cancelling a booked slot still "
                  "possible once the session started, for a member? (owner: client)\n  A:\n")
        self.assertNotIn("same question", self.run_ok("check"))  # too different for the exact check
        out = self.run_ok("questions", "--alike")
        self.assertIn("1 pair(s)", out)
        self.assertIn("after the session has started?  (UC-001, open)", out)
        self.assertNotIn("time zone", out)

    def test_raw_text_is_not_checked(self):
        note = self.new("int", "Pasted note")
        self.edit(note, "## Signals", "### SRC-1 · note · Nam\n\nSee UX-012 and UC-777.\n- [ ] Q: copied from the mail\n\n## Signals")
        self.run_ok("check")
        self.assertIn("0 unsettled", self.run_ok("questions"))

    def test_change_after_approval_is_an_error(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.run_ok("approve", "UC-001", "--by", "An")
        self.edit(uc, "\nversion: 1", "\nversion: 2")
        result = self.run_cmd("check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("changed after approval", result.stdout)

    def test_status_follows_the_workflow(self):
        self.new("feature", "Slot Booking")
        note = self.new("int", "Kickoff call")
        self.assertIn("INT-001 Kickoff call", self.run_ok("status"))
        self.edit(note, "status: raw", "status: extracted")
        self.add_signal(note, '| 1 | requirement | Members book a free slot | SRC-1: "book online" | slot-booking | new | |')
        self.assertIn("slot-booking: 1 from INT-001", self.run_ok("status"))
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "sources: []", "sources: [INT-001]")
        self.edit(note, "| new | |", "| drafted | UC-001 S1 |")
        status = json.loads(self.run_ok("status", "--json"))
        self.assertEqual(status["draft"], [])
        self.assertEqual(status["approve"], ["slot-booking: 1 — UC-001"])
        self.run_ok("approve", "UC-001", "--by", "An")
        status = json.loads(self.run_ok("status", "--json"))
        self.assertEqual(len(status["design"]), 1)
        self.assertEqual(len(status["stories"]), 1)

    def test_stale_design_is_reported(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        ux = self.new("ux", "Slot Booking", "--feature", "slot-booking")
        self.edit(ux, "built_from: []", "built_from: [UC-001@1]")
        self.assertNotIn("stale", self.run_ok("check"))
        self.edit(uc, "\nversion: 1", "\nversion: 2")
        self.assertIn("stale: built from UC-001@1", self.run_ok("check"))
        self.assertIn("UX-001 was built from UC-001@1", self.run_ok("status"))

    def test_signal_rows_are_checked(self):
        self.new("feature", "Slot Booking")
        note = self.new("int", "Kickoff call")
        self.add_signal(note, '| 1 | wish | Something | SRC-1: "x" | slot-booking | drafted | |')
        out = self.run_cmd("check").stdout
        self.assertIn("type 'wish' is not valid", out)
        self.assertIn("'Lands in' names no UC, BR or UX", out)

    def test_signal_command_changes_one_row(self):
        self.new("feature", "Slot Booking")
        note = self.new("int", "Kickoff call")
        self.add_signal(note, '| 1 | as-is | Staff book by phone | SRC-1: "x" | ? | new | |\n'
                              '| 2 | requirement | Book a slot | SRC-1: "y" | slot-booking | new | |')
        self.run_ok("signal", "INT-001", "1", "--status", "recorded", "--lands", "feature page", "--feature", "slot-booking")
        self.assertIn("| 1 | as-is | Staff book by phone | SRC-1: \"x\" | slot-booking | recorded | feature page |", note.read_text())
        self.assertIn("| slot-booking | new | |", note.read_text())  # row 2 is untouched
        self.assertIn("names no UC, BR or UX", self.run_cmd("signal", "INT-001", "2", "--status", "drafted", "--lands", "INT-001").stdout)
        self.assertNotEqual(self.run_cmd("signal", "INT-001", "9", "--status", "new").returncode, 0)
        self.run_ok("signal", "INT-001", "1", "2", "--status", "question")
        self.assertEqual(note.read_text().count("| question |"), 2)
        self.assertIn("2 in INT-001", self.run_ok("status", "slot-booking"))
        self.edit(note, "## Open questions\n", "## Open questions\n\n- [ ] Q: By phone or online? (owner: client)\n  A:\n")
        self.assertIn("By phone or online?", self.run_ok("questions", "--feature", "slot-booking"))
        self.assertNotEqual(self.run_cmd("signal", "INT-001", "2", "--status", "done").returncode, 0)

    def test_check_takes_an_id_and_refuses_what_it_cannot_check(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.assertIn("1 file(s) checked", self.run_cmd("check", "UC-001").stdout)
        self.assertNotEqual(self.run_cmd("check", "UC-9").returncode, 0)
        self.assertNotEqual(self.run_cmd("check", "bigin.md").returncode, 0)
        uc.write_text(uc.read_text().replace("type: use-case", "type: usecase"))
        self.assertIn("no known 'type'", self.run_cmd("check").stdout)
        self.assertEqual(self.new("uc", "Cancel", "--feature", "slot-booking").name, "UC-002-cancel.md")

    def test_answer_is_read_in_any_layout(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "## Open questions\n", "## Open questions\n\n"
                  "- [ ] Q: How long is a slot when the member\n  books it online? (owner: Client)\n"
                  "  Options: a) 30 minutes (recommended)\n  · b) 60 minutes\n\nA: a (Anna, 2026-01-05)\n"
                  "* [ ] Q: Who may cancel a booking for a member? (owner: team)\n  A:\n")
        out = self.run_ok("questions")
        self.assertIn("[client, answered - not applied yet] How long is a slot when the member books it online?", out)
        self.assertIn("[team] Who may cancel", out)

    def test_delta_story_ends_the_stale_warning(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.new("ep", "Members book online", "--feature", "slot-booking")
        old = self.new("us", "Book a free slot", "--epic", "EP-001")
        self.edit(old, "built_from: []", "built_from: [UC-001@1]")
        self.assertNotEqual(self.run_cmd("approve", "US-001", "--by", "Nam").returncode, 0)  # UC-001 is a draft
        self.assertNotEqual(self.run_cmd("approve", "UC-001", "--by", " ").returncode, 0)
        self.run_ok("approve", "UC-001", "--by", "Nam")
        self.run_ok("approve", "US-001", "--by", "Nam")
        self.edit(uc, "version: 1", "version: 2")
        self.assertIn("US-001 was built from UC-001@1", self.run_ok("status", "UC-001"))
        new = self.new("us", "Book a slot, changed", "--epic", "EP-001")
        self.edit(new, "built_from: []", "built_from: [UC-001@2]")
        self.edit(new, "---\n\n#", "delta_of: US-001\n---\n\n#")
        self.assertNotIn("US-001 was built from", self.run_ok("status", "slot-booking"))
        self.assertNotEqual(self.run_cmd("status", "no-such-feature").returncode, 0)

    def test_titles_are_cleaned(self):
        note = self.new("int", " [URGENT] fix | this\nstatus: withdrawn ")
        self.assertIn("title: [URGENT] fix / this status: withdrawn\nstatus: raw", note.read_text())
        self.assertIn("[URGENT] fix / this", self.run_ok("status"))
        self.assertNotEqual(self.run_cmd("new", "int", "  ").returncode, 0)
        self.assertNotEqual(self.run_cmd("new", "int", "Lost", "--file", "nope.txt").returncode, 0)
        self.assertEqual(len(list((self.vault / "00-inbox").glob("INT-*.md"))), 1)

    def test_pipe_inside_a_cell_is_an_error(self):
        self.new("feature", "Slot Booking")
        note = self.new("int", "Kickoff call")
        self.add_signal(note, '| 1 | requirement | Book a | b slot | SRC-1: "x" | slot-booking | new | |')
        self.assertIn("Is there a '|' inside a cell", self.run_cmd("check").stdout)
        self.assertNotEqual(self.run_cmd("signal", "INT-001", "1", "--status", "rejected").returncode, 0)
        self.assertIn("| slot-booking | new |", note.read_text())

    def test_ids_in_quotes_and_the_log_are_not_links(self):
        self.new("feature", "Slot Booking")
        src = self.vault / "US-001-story.txt"
        src.write_text("As in EP-009, we need this\n")
        self.run_ok("new", "int", "Client stories", "--file", str(src))
        note = next((self.vault / "00-inbox").glob("INT-001-*.md"))
        self.add_signal(note, '| 1 | requirement | Do it | SRC-1: "As in EP-009, we need this" | slot-booking | new | |')
        self.run_ok("check")

    def test_parallel_new_gives_different_ids(self):
        self.new("feature", "Slot Booking")
        runs = [subprocess.Popen([sys.executable, str(BIGIN), "new", "br", f"Rule {i}", "--feature", "slot-booking"],
                                 cwd=self.vault, stdout=subprocess.PIPE, text=True) for i in range(8)]
        ids = [r.communicate()[0].split()[0] for r in runs]
        self.assertEqual(len(set(ids)), 8, ids)

    def test_trace_shows_both_directions(self):
        self.new("feature", "Slot Booking")
        self.new("int", "Kickoff call")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "sources: []", "sources: [INT-001]")
        self.assertRegex(self.run_ok("trace", "UC-001"), r"Uses \(mentions\):\n\s+INT-001")
        self.assertRegex(self.run_ok("trace", "INT-001"), r"Used by \(mentioned in\):\n\s+UC-001")
        self.assertIn("UC-001", self.run_ok("trace", "slot-booking"))

    def hook(self, path):
        payload = json.dumps({"tool_input": {"file_path": str(path)}, "cwd": str(self.vault)})
        return self.run_cmd("hook", stdin=payload)

    def test_hook_blocks_a_bad_write_and_refreshes_the_index(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        good = self.hook(uc)
        self.assertEqual((good.returncode, good.stdout), (0, ""))
        self.edit(uc, "title: Book a slot", "title: Reserve a slot")
        self.edit(uc, "status: draft", "status: approved")
        bad = self.hook(uc)
        self.assertEqual(bad.returncode, 0)
        self.assertEqual(json.loads(bad.stdout)["decision"], "block")
        self.assertIn("Reserve a slot", (self.vault / "INDEX.md").read_text())

    def test_hook_finds_a_vault_inside_the_project_folder(self):
        with tempfile.TemporaryDirectory() as project:
            vault = Path(project).resolve() / "brain"
            subprocess.run([sys.executable, str(BIGIN), "init", str(vault)], check=True, capture_output=True)
            note = vault / "00-inbox" / "INT-001-call.md"
            note.write_text("---\nid: INT-001\ntype: intake\ntitle: Call\nstatus: nonsense\n---\n\n## Raw\n\n## Signals\n")
            result = subprocess.run([sys.executable, str(BIGIN), "hook"], cwd=project, capture_output=True, text=True,
                                    input=json.dumps({"tool_input": {"file_path": str(note)}, "cwd": project}))
            self.assertEqual(json.loads(result.stdout)["decision"], "block")

    def test_hook_is_silent_outside_the_vault(self):
        with tempfile.TemporaryDirectory() as other:
            target = Path(other) / "notes.md"
            target.write_text("status: nonsense")
            result = subprocess.run([sys.executable, str(BIGIN), "hook"], cwd=other, capture_output=True, text=True,
                                    input=json.dumps({"tool_input": {"file_path": str(target)}, "cwd": other}))
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def sized_vault(self):
        self.new("feature", "Slot Booking")
        self.note = self.new("int", "Kickoff")
        self.add_signal(self.note, '| 1 | requirement | Book | SRC-1: "book" | slot-booking | new | |')
        self.draft = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(self.draft, "| S1 | | | |",
                  "| S1 | picks a day | shows slots | INT-001 #1 |\n"
                  "| S2 | picks a slot | books it | INT-001 #1 |\n"
                  "| S3 | prints | Dropped — not needed | INT-001 #1 |")
        self.edit(self.draft, "## Rules", "### A1 — no slot (from S1)\n\n"
                  "| Step | Actor does | System does | Source |\n|---|---|---|---|\n"
                  "| A1.1 | waits | says none | INT-001 #1 |\n\n## Rules")
        self.edit(self.draft, "## Open questions\n", "## Open questions\n\n- [ ] Q: How many days ahead? (owner: client)\n  A:\n")

    def size(self, *args):
        return json.loads(self.run_ok("size", *args, "--json"))[0]

    def test_a_draft_use_case_is_sized_and_kept_apart(self):
        self.sized_vault()
        size = self.size("slot-booking")
        row = size["use_cases"][0]
        self.assertEqual((row["status"], row["steps"], row["flows"], row["questions"]), ("draft", 3, 2, 1))
        self.assertEqual(size["totals"]["not approved"]["steps"], 3)
        self.assertEqual(size["totals"]["approved"]["use_cases"], 0)
        self.assertIn("not agreed yet", self.run_ok("size", "slot-booking"))

    def test_the_sheet_keeps_what_was_recorded(self):
        self.sized_vault()
        self.run_ok("size", "UC-001", "--cfp", "9")
        sheet = self.vault / "06-estimates" / "slot-booking.md"
        self.edit(sheet, "<!-- One block", "### UC-001@1 — 9 CFP\n\n<!-- One block")
        self.run_ok("size", "UC-001", "--actual", "12", "--by", "agent")
        self.run_ok("size", "slot-booking", "--sheet")
        text = sheet.read_text()
        self.assertIn("| 9 | v1 | 12 | agent |", text)
        self.assertIn("### UC-001@1 — 9 CFP", text)
        self.assertEqual(text.count("\n## Measurements"), 1)

    def test_a_changed_use_case_is_marked_to_measure_again(self):
        self.sized_vault()
        self.run_ok("size", "UC-001", "--cfp", "9")
        self.edit(self.draft, "version: 1", "version: 2")
        self.assertTrue(self.size("slot-booking")["use_cases"][0]["stale"])
        self.assertIn("Measure again", self.run_ok("size", "slot-booking"))

    def test_every_count_of_a_new_version_is_a_line_in_the_history(self):
        self.sized_vault()
        (self.vault / "rate.md").write_text("---\nhours_per_cfp: [2]\n---\n")
        self.env = {"BIGIN_ESTIMATE": str(self.vault / "rate.md")}
        self.run_ok("size", "UC-001", "--cfp", "9")
        first = self.size("slot-booking")["history"]
        self.assertEqual([(e["version"], e["cfp"], e["difference"], e["hours"]) for e in first],
                         [("v1", "9", "first count", "18 (18 to 18)")])
        self.assertTrue((self.vault / "08-history" / "UC-001@1.md").is_file())  # the next count is compared with it
        self.assertEqual(self.run_cmd("size", "UC-001", "--added", "1").returncode, 2)  # nothing to compare with yet
        self.edit(self.draft, "version: 1", "version: 2")
        self.edit(self.draft, "— created", "— created\n- v2 (2026-12-24) — a waiting list is added, INT-001 #1")
        self.run_ok("size", "UC-001", "--cfp", "11", "--added", "3", "--changed", "1", "--removed", "1")
        size = self.size("slot-booking")
        self.assertEqual(size["changes"], [])  # not in production: it is still built as a whole
        self.assertEqual(size["totals"]["not approved"]["hours"], [22, 22, 22])
        last = size["history"][-1]
        self.assertEqual([last[k] for k in ("version", "cfp", "difference", "added", "changed", "removed", "hours")],
                         ["v2", "11", "+2", "3", "1", "1", "22 (22 to 22)"])
        self.assertEqual(last["what"], "v2: a waiting list is added, INT-001 #1")
        self.run_ok("size", "UC-001", "--cfp", "12")  # a second count of the same version corrects its line
        self.run_ok("size", "slot-booking", "--sheet")
        history = self.size("slot-booking")["history"]
        self.assertEqual([(e["version"], e["difference"], e["added"]) for e in history],
                         [("v1", "first count", ""), ("v2", "+3", "3")])
        self.assertIn("## Estimate history", self.run_ok("size", "UC-001"))
        text = (self.vault / "06-estimates" / "slot-booking.md").read_text()
        self.assertLess(text.index("## Estimate history"), text.index("## Technical assessment"))
        self.assertIn("| UC-001 | v2 | 12 | +3 | 3 | 1 | 1 | 24 (24 to 24) | v2: a waiting list is added, INT-001 #1 |", text)

    def test_the_text_of_a_counted_draft_gives_way_to_the_approved_text(self):
        self.new("feature", "Slot Booking")
        self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.run_ok("size", "UC-001", "--cfp", "5")
        kept = self.vault / "08-history" / "UC-001@1.md"
        self.assertIn("status: draft", kept.read_text())
        self.run_ok("approve", "UC-001", "--by", "An")
        self.assertIn("status: approved", kept.read_text())

    def test_no_hours_without_a_rate_of_our_own(self):
        self.sized_vault()
        self.run_ok("size", "UC-001", "--cfp", "10")
        size = self.size("slot-booking")
        self.assertIsNone(size["rate"])
        self.assertIsNone(size["totals"]["not approved"]["hours"])
        (self.vault / "rate.md").write_text("---\nhours_per_cfp: [2, 4]\n---\n")
        self.env = {"BIGIN_ESTIMATE": str(self.vault / "rate.md")}
        self.assertEqual(self.size("slot-booking")["totals"]["not approved"]["hours"], [20, 30, 40])

    def test_the_rate_is_learned_from_finished_use_cases(self):
        self.sized_vault()
        for n, hours in enumerate((20, 30, 40, 30, 30), start=2):
            self.new("uc", f"Goal {n}", "--feature", "slot-booking")
            self.run_ok("size", f"UC-00{n}", "--cfp", "10", "--actual", str(hours))
        self.run_ok("size", "UC-001", "--cfp", "10")
        size = self.size("slot-booking")
        self.assertEqual(size["rate"], [2.0, 3.0, 4.0])
        self.assertIn("5 finished use cases", size["rate_from"])

    def test_complexity_is_kept_and_multiplies_the_hours(self):
        self.sized_vault()
        self.run_ok("size", "UC-001", "--cfp", "10")
        self.run_ok("size", "UC-001", "--complexity", "Very High")
        (self.vault / "rate.md").write_text("---\nhours_per_cfp: [2, 4]\ncomplexity_factors: [0.8, 1, 1.5, 2]\n---\n")
        self.env = {"BIGIN_ESTIMATE": str(self.vault / "rate.md")}
        self.run_ok("size", "slot-booking", "--sheet")
        text = (self.vault / "06-estimates" / "slot-booking.md").read_text()
        self.assertIn("| very-high v1 | 10 | v1 |", text)
        self.assertEqual(text.count("\n## Technical assessment"), 1)
        size = self.size("slot-booking")
        self.assertEqual((size["use_cases"][0]["complexity"], size["use_cases"][0]["factor"]), ("very-high", 2.0))
        self.assertEqual(size["totals"]["not approved"]["hours"], [40, 60, 80])
        self.assertIn("20 after complexity", self.run_ok("size", "slot-booking"))
        self.edit(self.draft, "version: 1", "version: 2")
        self.assertIn("Assess again", self.run_ok("size", "slot-booking"))
        self.assertEqual(self.run_cmd("size", "UC-001", "--complexity", "hard").returncode, 2)

    def test_without_factors_complexity_is_shown_not_counted(self):
        self.sized_vault()
        self.run_ok("size", "UC-001", "--cfp", "10", "--complexity", "high")
        (self.vault / "rate.md").write_text("---\nhours_per_cfp: [2]\n---\n")
        self.env = {"BIGIN_ESTIMATE": str(self.vault / "rate.md")}
        self.assertEqual(self.size("slot-booking")["totals"]["not approved"]["hours"], [20, 20, 20])
        self.assertIn("not counted in the hours", self.run_ok("size", "slot-booking"))

    def test_a_sheet_from_before_complexity_is_still_read(self):
        self.sized_vault()
        self.run_ok("size", "UC-001", "--cfp", "9", "--actual", "12")
        sheet = self.vault / "06-estimates" / "slot-booking.md"
        old = "\n".join("|".join(line.split("|")[:7] + line.split("|")[8:]) if line.startswith("|") else line
                        for line in sheet.read_text().splitlines())  # the table without its Complexity column
        self.assertNotIn("Complexity |", old)
        old = old[:old.index("\n## Technical assessment")] + old[old.index("\n## Measurements"):]
        sheet.write_text(old)
        row = self.size("slot-booking")["use_cases"][0]
        self.assertEqual((row["cfp"], row["actual"], row["complexity"]), (9, 12, ""))

    def test_size_refuses_a_cell_without_a_use_case(self):
        self.sized_vault()
        result = self.run_cmd("size", "slot-booking", "--cfp", "9")
        self.assertEqual(result.returncode, 2)

    def built_vault(self):
        """UC-001 approved, sized at 9 CFP and in production; then a change request adds a step: version 2."""
        self.new("feature", "Slot Booking")
        self.note = self.new("int", "Kickoff")
        self.add_signal(self.note, '| 1 | requirement | Book | SRC-1: "book" | slot-booking | new | |')
        self.uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(self.uc, "| S1 | | | |", "| S1 | picks a day | shows slots | INT-001 #1 |")
        self.run_ok("approve", "UC-001", "--by", "An")
        self.run_ok("size", "UC-001", "--cfp", "9")
        self.run_ok("built", "slot-booking")
        self.sheet = self.vault / "06-estimates" / "slot-booking.md"

    def change(self):
        self.edit(self.uc, "| INT-001 #1 |", "| INT-001 #1 |\n| S2 | adds a note | saves the note | INT-001 #1 |")
        self.edit(self.uc, "\nversion: 1", "\nversion: 2")
        self.edit(self.uc, "status: approved", "status: draft")

    def test_a_built_use_case_is_not_work_to_do(self):
        self.built_vault()
        self.assertTrue((self.vault / "08-history" / "UC-001@1.md").is_file())
        self.assertIn("built_version: 1", self.uc.read_text())
        size = self.size("slot-booking")
        self.assertEqual((size["use_cases"][0]["state"], size["built"]), ("built", {"use_cases": 1, "cfp": 9}))
        self.assertEqual(size["totals"]["approved"]["use_cases"], 0)
        self.assertIn("In production", self.run_ok("size", "slot-booking"))
        self.assertEqual(self.run_cmd("size", "UC-001", "--added", "2").returncode, 2)  # nothing changed yet

    def test_only_the_change_to_a_built_use_case_is_sized(self):
        self.built_vault()
        self.change()
        (self.vault / "rate.md").write_text("---\nhours_per_cfp: [2]\ncomplexity_factors: [0.8, 1, 1.5, 2]\n---\n")
        self.env = {"BIGIN_ESTIMATE": str(self.vault / "rate.md")}
        size = self.size("slot-booking")
        self.assertEqual((size["use_cases"][0]["state"], size["totals"]["not approved"]["use_cases"]), ("change", 0))
        self.assertEqual((size["changes"][0]["from"], size["changes"][0]["cfp"]), ("1", None))
        self.run_ok("size", "UC-001", "--added", "2", "--changed", "1", "--removed", "0", "--cfp", "11")
        self.run_ok("size", "UC-001", "--complexity", "high")
        change = self.size("slot-booking")["changes"][0]
        self.assertEqual((change["cfp"], change["level"], change["hours"]), (3, "high", [9, 9, 9]))  # 3 x 1.5 x 2
        self.assertIn("the rate of new work", self.size("slot-booking")["change_rate_from"])
        text = self.sheet.read_text()
        self.assertIn("| UC-001 from v1 | draft v2 | 2 | 1 |  | 0 |  | 3 | 3 | v2 | high v2 | 9 (9 to 9) |", text)
        self.assertIn("| 11 | v2 |", text)  # the whole use case after the change, next to the size of the change
        self.assertIn("Changes, not agreed yet", text)
        (self.vault / "rate.md").write_text("---\nhours_per_cfp: [2]\nhours_per_cfp_change: [3, 5]\nhours_per_change: [4]\n---\n")
        self.assertEqual(self.size("slot-booking")["changes"][0]["hours"], [13, 16, 19])  # 3 x rate + 4
        self.edit(self.uc, "\nversion: 2", "\nversion: 3")
        self.assertTrue(self.size("slot-booking")["changes"][0]["stale"])

    def test_a_small_change_and_one_counted_elsewhere_weigh_less(self):
        self.built_vault()
        self.change()
        (self.vault / "rate.md").write_text("---\nhours_per_cfp_change: [4]\nhours_per_change: [2]\n---\n")
        self.env = {"BIGIN_ESTIMATE": str(self.vault / "rate.md")}
        self.assertEqual(self.run_cmd("size", "UC-001", "--small", "x").returncode, 2)
        self.run_ok("size", "UC-001", "--added", "1", "--changed", "3", "--removed", "0", "--small", "2", "--elsewhere", "1")
        change = self.size("slot-booking")["changes"][0]
        self.assertEqual((change["cfp"], change["priced"], change["hours"]), (4, 3, [14, 14, 14]))  # no weight set: 3 x 4 + 2
        (self.vault / "rate.md").write_text(
            "---\nhours_per_cfp_change: [4]\nhours_per_change: [2]\nsmall_change_weight: [0.5]\n---\n")
        change = self.size("slot-booking")["changes"][0]
        self.assertEqual((change["cfp"], change["priced"], change["hours"]), (4, 2, [10, 10, 10]))  # 4 - 1 - 2 x 0.5
        text = self.run_ok("size", "slot-booking", "--sheet")
        self.assertIn("| UC-001 from v1 | draft v2 | 1 | 3 | 2 | 0 | 1 | 4 | 2 | v2 |", text)
        self.assertIn("4 CFP changed, priced as 2", text)
        self.assertNotIn("not marked", text)
        self.run_ok("size", "UC-001", "--elsewhere", "4", "--small", "0")  # all of it is built in another use case
        self.assertEqual(self.size("slot-booking")["changes"][0]["hours"], [2, 2, 2])  # still tested and released
        old = "| UC-001 from v1 | draft v2 | 2 | 1 | 0 | 3 | v2 | high v2 | 9 (9 to 9) |  |  |  |"  # a sheet of 2.8.0
        self.sheet.write_text(re.sub(r"^\| UC-001 from v1 .*$", old, self.sheet.read_text(), flags=re.M))
        change = self.size("slot-booking")["changes"][0]
        self.assertEqual((change["cfp"], change["level"], change["small"]), (3, "high", ""))
        self.assertIn("not marked, so priced in full: UC-001", self.run_ok("size", "slot-booking"))  # count it again
        self.run_ok("size", "UC-001", "--changed", "3", "--small", "1", "--elsewhere", "0")
        self.run_ok("size", "UC-001", "--added", "1", "--changed", "2", "--removed", "0")  # a new count without its marks
        change = self.size("slot-booking")["changes"][0]
        self.assertEqual((change["small"], change["unmarked"]), ("", True))
        self.assertIn("does not add up", self.run_cmd("size", "UC-001", "--cfp", "12", "--added", "1", "--removed", "0").stderr)
        self.assertEqual(self.run_cmd("size", "UC-001", "--cfp", "10", "--added", "1", "--removed", "0").stderr, "")

    def two_features(self):
        """A rule in one feature, and a newer rule in another feature that says something else on the same thing."""
        self.new("feature", "Mover Selection")
        self.new("feature", "Separate Bookings")
        self.new("int", "Kickoff")
        old = self.new("br", "Booking a quotation creates one booking per selected offer", "--feature", "mover-selection")
        self.edit(old, "## Why", "If a consumer books a quotation, then the system must create one new booking "
                                 "for each selected offer.\n\n## Why")
        other = self.new("br", "A mover profile shows its licence number", "--feature", "mover-selection")
        self.edit(other, "## Why", "If a mover has a licence, then the system must show its number on the profile.\n\n## Why")
        new = self.new("br", "Household goods and vehicle shipping never share one booking", "--feature", "separate-bookings")
        self.edit(new, "## Why", "If a consumer books household goods and vehicle shipping, then the system must "
                                 "create two bookings, one per service.\n\n## Why")
        return old, other, new

    def test_near_finds_the_rule_on_the_same_subject_in_another_feature(self):
        self.two_features()
        out = self.run_ok("near", "BR-003")
        rules = [l.split()[0] for l in out.split("Use cases that")[0].splitlines() if l.startswith("  BR-")]
        self.assertEqual(rules[0], "BR-001", out)  # the closest, though it belongs to another feature
        self.assertIn("mover-selection", out)
        self.assertIn("booking create", out)  # why: both say what creates a booking
        self.assertNotIn("BR-003  draft", out)  # never itself
        self.assertIn("BR-001", self.run_ok("near", "--text", "the system creates one booking per service"))
        self.assertEqual(self.run_cmd("near").returncode, 2)
        self.assertEqual(self.run_cmd("near", "INT-001").returncode, 1)

    def test_near_reaches_a_rule_through_the_use_case_that_does_the_same_job(self):
        self.two_features()
        steps = "| S1 | picks a mover for household goods and vehicle shipping and books the quotation | {} | INT-001 #1 |"
        old = self.new("uc", "Book a marketplace quotation", "--feature", "mover-selection")
        self.edit(old, "| S1 | | | |", steps.format("creates the booking and confirms it to the consumer"))
        self.edit(old, "rules: []", "rules: [BR-001, BR-002]")
        new = self.new("uc", "Book both services as two bookings", "--feature", "separate-bookings")
        self.edit(new, "| S1 | | | |", steps.format("creates the bookings and confirms them to the consumer"))
        self.edit(new, "rules: []", "rules: [BR-003]")
        out = self.run_ok("near", "BR-003", "-n", "0")  # no room in the list of the closest: the use case still shows
        self.assertIn("UC-001", out)
        self.assertIn("does much the same as UC-002, which applies it: read its steps and its Rules table", out)
        self.assertIn("applied with it in UC-001", self.run_ok("near", "UC-001", "--all"))

    def test_a_new_or_changed_rule_waits_until_it_is_compared(self):
        old, _, new = self.two_features()
        def waiting():  # the lines under `compare` in bigin status
            found = re.search(r"^compare — .*\n((?:  .*\n)*)", self.run_ok("status"), re.M)
            return found.group(1) if found else ""

        line = "separate-bookings: 1 — BR-003"
        self.assertIn(line, waiting())
        self.assertIn("BR-003 --compared", self.run_ok("near", "BR-003"))
        self.assertIn("was not read against the rules on the same subject", self.run_ok("check", "BR-003"))
        self.assertEqual(self.run_cmd("near", "UC-009", "--compared").returncode, 1)
        self.run_ok("near", "BR-003", "--compared")
        self.assertIn("compared: 1", new.read_text())
        self.assertNotIn(line, waiting())
        self.assertNotIn("not read against", self.run_ok("check", "BR-003"))
        self.assertNotIn("--compared", self.run_ok("near", "BR-003"))
        self.edit(new, "\nversion: 1", "\nversion: 2")  # the rule changes: it is read again
        self.assertIn(line, waiting())
        self.edit(new, "sources: []", "sources: [INT-001]")
        self.assertIn("was not read against", self.run_ok("approve", "BR-003", "--by", "An"))  # a warning, not a stop
        # a rule from before the plugin kept this is followed from its next change on, not before
        text = re.sub(r"^compared:.*\n", "", old.read_text(), flags=re.M)
        old.write_text(re.sub(r"- v1 \([\d-]+\)", "- v1 (2026-11-27)", text))
        self.assertNotIn("BR-001", waiting())
        self.edit(old, "\nversion: 1", "\nversion: 2")
        old.write_text(old.read_text() + "- v2 (2026-12-26) — one booking per service for an offer that covers both\n")
        self.assertIn("BR-001", waiting())

    def test_a_change_the_client_turns_down_is_taken_out(self):
        self.built_vault()
        self.new("ep", "Members book online", "--feature", "slot-booking")
        story = self.new("us", "Book a free slot", "--epic", "EP-001")
        self.edit(story, "built_from: []", "built_from: [UC-001@1]")
        self.change()
        self.run_ok("size", "UC-001", "--added", "2", "--cfp", "11")
        self.assertIn("US-001 was built from UC-001@1", self.run_ok("status", "slot-booking"))
        self.assertEqual(self.run_cmd("restore", "UC-001", "--why", " ").returncode, 2)
        out = self.run_ok("restore", "UC-001", "--why", "the client turned the change down, INT-001 #1")
        self.assertIn("UC-001 is version 3", out)
        text = self.uc.read_text()
        self.assertNotIn("adds a note", text)
        for line in ("version: 3", "status: approved", "approved_version: 3", "restored: v1 as v3", "built_version: 1"):
            self.assertIn(line, text)
        self.assertIn("back to the text of v1, approved by An: the client turned the change down", text)
        self.assertIn("adds a note", (self.vault / "08-history" / "UC-001@2.md").read_text())  # nothing is lost
        self.run_ok("check")
        self.assertNotIn("US-001 was built from", self.run_ok("status", "slot-booking"))  # version 3 is the text of version 1
        size = self.size("slot-booking")
        self.assertEqual((size["use_cases"][0]["state"], size["use_cases"][0]["cfp"], size["use_cases"][0]["stale"]),
                         ("built", 9, False))
        self.assertEqual((size["changes"][0]["outcome"], size["changes"][0]["open"]), ("taken out v3", False))
        self.assertEqual([(e["version"], e["cfp"], e["difference"]) for e in size["history"]],
                         [("v1", "9", "first count"), ("v2", "11", "+2"), ("v3", "9", "-2")])
        self.assertIn("back to the text of v1", size["history"][-1]["what"])
        self.assertEqual(self.run_cmd("restore", "UC-001", "--why", "again").returncode, 1)
        self.edit(self.uc, "\nversion: 3", "\nversion: 4")  # a later change is a new row, and version 4 is not version 1
        self.edit(self.uc, "status: approved", "status: draft")
        size = self.size("slot-booking")
        self.assertEqual([c["open"] for c in size["changes"]], [False, True])
        self.assertIn("US-001 was built from UC-001@1", self.run_ok("status", "slot-booking"))

    def test_an_agreed_change_that_is_built_moves_the_version_in_production(self):
        self.built_vault()
        self.change()
        self.run_ok("size", "UC-001", "--added", "2", "--changed", "1")
        self.assertEqual(self.run_cmd("size", "UC-001", "--actual", "10").returncode, 2)  # not agreed yet
        self.run_ok("approve", "UC-001", "--by", "An")
        self.assertIn("Version 2 is recorded", self.run_ok("size", "UC-001", "--actual", "10", "--by", "person"))
        self.assertIn("built_version: 2", self.uc.read_text())
        size = self.size("slot-booking")
        self.assertEqual(size["use_cases"][0]["state"], "built")
        self.assertEqual((size["changes"][0]["outcome"], size["changes"][0]["actual"]), ("built v2", "10"))
        self.assertIn("| UC-001 from v1 |  | 2 | 1 |  |  |  | 3 | 3 | v2 |  |  | 10 | person | built v2 |", self.sheet.read_text())

    def test_hours_of_a_first_build_record_the_version_in_production(self):
        self.new("feature", "Slot Booking")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.run_ok("approve", "UC-001", "--by", "An")
        self.run_ok("size", "UC-001", "--cfp", "9", "--actual", "20")
        self.assertIn("built_version: 1", uc.read_text())
        self.assertEqual(self.run_cmd("built", "UC-001", "--version", "4").returncode, 1)


    FACTS = "|---|------|--------------------|--------|-------|"

    def test_domain_page_is_checked_and_cited(self):
        self.assertTrue((self.vault / "01-requirements/DOMAIN.md").exists())
        self.new("feature", "Slot Booking")
        page = self.new("dom", "Gym safety law", "--feature", "slot-booking")
        self.assertEqual(page.relative_to(self.vault).as_posix(), "01-requirements/domain/DOM-001-gym-safety-law.md")
        self.assertNotIn("ERROR", self.run_ok("check"))
        self.edit(page, self.FACTS, self.FACTS + "\n| 1 | A class holds at most 20 people | Booking stops at 20 "
                  "| Fire code §4 — https://example.org | sure |\n| 2 | Staff must be present | | | checked |")
        out = self.run_cmd("check").stdout
        self.assertIn("fact #1: trust 'sure' is not one of", out)
        self.assertIn("fact #2: trust is checked but no source is named", out)
        self.edit(page, "| sure |", "| checked |")
        self.edit(page, "| | | checked |", "| | | memory |")
        self.assertNotIn("ERROR", self.run_ok("check"))
        self.new("int", "Kickoff")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "sources: []", "sources: [INT-001]")
        self.edit(uc, "| S1 | | | |", "| S1 | Member books | Stops at 20 (Fire code §4) | DOM-001 #1 |\n"
                  "| S2 | Member pays | Takes the fee | INT-001 #1 · DOM-001 #7 |")
        out = self.run_cmd("check").stdout
        self.assertIn("names DOM-001 #7, but DOM-001 has no fact #7", out)
        self.assertIn("step(s) S1 name only a domain fact or a library document as their source", out)
        self.assertIn("Steps with no source at all - read these: S1", self.run_ok("card", "UC-001"))
        self.edit(uc, "| DOM-001 #1 |", "| assumed A1 · DOM-001 #1 |")
        self.edit(uc, "· DOM-001 #7", "· DOM-001 #2")
        self.assertNotIn("DOM-001", self.run_ok("check"))
        self.assertIn("DOM-001", self.run_ok("trace", "UC-001"))
        self.assertIn("| Gym safety law | slot-booking | 2 |", (self.vault / "INDEX.md").read_text())
        self.run_ok("approve", "UC-001", "--by", "Nam")
        self.run_ok("pack", "slot-booking")
        self.assertIn("A class holds at most 20 people", (self.vault / "05-handoff/slot-booking/domain.md").read_text())

    def test_research_waits_until_a_page_names_the_feature(self):
        self.new("feature", "Slot Booking")
        note = self.new("int", "Kickoff")
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["research"], [])
        self.edit(note, "status: raw", "status: extracted")
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["research"], ["the project: no domain page yet"])
        self.new("dom", "Gym safety law", "--feature", "slot-booking")
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["research"], [])
        self.new("feature", "Payments")
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["research"],
                         ["payments: no domain page names this feature"])
        self.assertEqual(json.loads(self.run_ok("status", "slot-booking", "--json"))["research"], [])
        self.edit(self.vault / "bigin.md", "domain_research: on", "domain_research: off")
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["research"], [])

    def test_design_may_start_from_a_draft_with_no_open_question(self):
        self.new("feature", "Slot Booking")
        self.new("int", "Kickoff")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "sources: []", "sources: [INT-001]")
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["design"], [])  # not written yet
        self.edit(uc, "| S1 | | | |", "| S1 | Member books | Saves the booking | INT-001 #1 |")
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["design"],
                         ["UC-001 Book a slot (slot-booking, draft)"])
        self.edit(uc, "## Open questions\n", "## Open questions\n\n- [ ] Q: How many slots a day? (owner: client)\n  A:\n")
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["design"], [])
        self.edit(uc, "  A:\n", "  A: one, Anna 2026-12-01 (applied v1)\n")
        ux = self.new("ux", "Slot Booking", "--feature", "slot-booking")
        self.edit(ux, "built_from: []", "built_from: [UC-001@1]")
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["design"], [])
        self.assertIn("built from UC-001, which is not approved yet", self.run_ok("approve", "UX-001", "--by", "Nam"))
        self.edit(self.vault / "bigin.md", "design_from: draft", "design_from: approved")
        self.new("uc", "Cancel", "--feature", "slot-booking")
        self.edit(self.vault / "01-requirements/use-cases/UC-002-cancel.md", "| S1 | | | |", "| S1 | a | b | INT-001 #2 |")
        self.assertEqual(json.loads(self.run_ok("status", "--json"))["design"], [])


    # ---------- the library ----------

    def workbook(self, name="Defect report.xlsx", header="Reported by"):
        main = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        path = self.vault.parent / name
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("xl/workbook.xml", f'<workbook {main} xmlns:r="http://schemas.openxmlformats.org/officeDocument/'
                       '2006/relationships"><sheets><sheet name="Defects" sheetId="1" r:id="rId1"/></sheets></workbook>')
            z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/'
                       '2006/relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
            z.writestr("xl/sharedStrings.xml", f"<sst {main}><si><t>{header}</t></si><si><t>Tail | reg</t></si></sst>")
            z.writestr("xl/worksheets/sheet1.xml", f'<worksheet {main}><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c>'
                       '<c r="B1" t="s"><v>1</v></c></row><row r="2"><c r="C2"><f>A2+1</f><v>7</v></c></row></sheetData>'
                       '<mergeCells><mergeCell ref="A4:C4"/></mergeCells><dataValidations><dataValidation type="list" '
                       'sqref="B2:B9"><formula1>"Open,Closed"</formula1></dataValidation></dataValidations></worksheet>')
        self.addCleanup(path.unlink, missing_ok=True)
        return path

    def outline(self, card):
        self.edit(card, "|------|-------|-------|", "|------|-------|-------|\n| Defects | one row per defect | sheet Defects |")

    def test_a_document_is_filed_in_the_library_with_a_text_copy(self):
        note = self.new("int", "Anna sends the template")
        out = self.run_ok("new", "ref", "Defect report template", "--kind", "client", "--file", str(self.workbook()),
                          "--from", "INT-001", "--revision", "2026-11")
        card = self.vault / "07-library/REF-001-defect-report-template.md"
        self.assertIn("REF-001 INT-001 SRC-1", out)
        self.assertTrue((self.vault / "07-library/files/REF-001/v1/Defect report.xlsx").is_file())
        copy = (self.vault / "07-library/files/REF-001/v1/Defect report.xlsx.md").read_text()
        for part in ("## Sheet: Defects", "| 1 | Reported by | Tail / reg |  |", "=A2+1 → 7", "Merged cells: A4:C4",
                     '- B2:B9 — list: "Open,Closed"'):
            self.assertIn(part, copy)
        text = card.read_text()
        for part in ("kind: client", "revision: 2026-11", "received_from: INT-001", "| 1 | 2026-11 |", "sha256 "):
            self.assertIn(part, text)
        self.assertIn("### SRC-1 · reference · REF-001 version 1", note.read_text())
        self.assertIn("status: raw", note.read_text())
        self.assertIn("REF-001 Defect report template: no outline", self.run_ok("status"))
        self.outline(card)
        self.assertNotIn("library —", self.run_ok("status"))
        self.assertIn("| [REF-001](07-library/REF-001-defect-report-template.md) | Defect report template | client |",
                      (self.vault / "INDEX.md").read_text())
        # a quote from the document is checked against its text copy
        self.add_signal(note, '| 1 | requirement | Keep who reported | SRC-1: "Reported by" | ? | question | |\n'
                              '| 2 | requirement | Keep the station | SRC-1: "Station code" | ? | question | |')
        self.assertIn("1 signal(s) whose quote is not in the source, word for word: #2", self.run_ok("check"))

    def test_a_new_revision_makes_what_names_the_old_one_stale(self):
        self.new("feature", "Slot Booking")
        self.new("int", "Kickoff")
        self.run_ok("new", "ref", "Template", "--kind", "client", "--file", str(self.workbook()))
        card = self.vault / "07-library/REF-001-template.md"
        self.outline(card)
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "| S1 | | | |", "| S1 | a | b | REF-001@1 col A |")
        self.edit(uc, "sources: []", "sources: [INT-001]")
        self.assertIn("step(s) S1 name only a domain fact or a library document", self.run_ok("check"))
        self.edit(uc, "REF-001@1 col A", "INT-001 #1 · REF-001@1 col A")
        self.assertNotIn("stale", self.run_ok("check"))
        # the same name with other content is refused without a revision
        changed = self.workbook(header="Raised by")
        self.assertIn("already holds a different", self.run_cmd("attach", "REF-001", str(changed)).stderr)
        out = self.run_ok("attach", "REF-001", str(changed), "--revision", "2026-12", "--from", "INT-001")
        self.assertIn("REF-001 version 2", out)
        self.assertTrue((self.vault / "07-library/files/REF-001/v2/Defect report.xlsx.md").is_file())
        self.assertTrue((self.vault / "07-library/files/REF-001/v1/Defect report.xlsx").is_file())
        self.assertIn("version: 2", card.read_text())
        self.assertIn("| 2 | 2026-12 |", card.read_text())
        self.assertIn("stale: names REF-001@1, but REF-001 is now version 2", self.run_cmd("check").stdout)
        self.assertIn("UC-001 names REF-001@1; REF-001 is now version 2", "\n".join(
            json.loads(self.run_ok("status", "--json"))["refresh"]))
        self.edit(uc, "REF-001@1", "REF-001@3")
        self.assertIn("names REF-001@3, but REF-001 is at version 2", self.run_cmd("check").stdout)

    def test_a_filed_document_may_not_change_and_may_stay_outside(self):
        self.run_ok("new", "ref", "Template", "--kind", "client", "--file", str(self.workbook()))
        self.outline(self.vault / "07-library/REF-001-template.md")
        self.assertNotIn("ERROR", self.run_ok("check"))
        (self.vault / "07-library/files/REF-001/v1/Defect report.xlsx").write_bytes(b"edited")
        self.assertIn("was changed after it was filed", self.run_cmd("check").stdout)
        (self.vault / "07-library/files/REF-001/v1/Defect report.xlsx").unlink()
        self.assertIn("which is not there", self.run_cmd("check").stdout)
        manual = self.vault.parent / "manual.pdf"
        manual.write_bytes(b"%PDF-1.7\x00\xff")
        self.addCleanup(manual.unlink, missing_ok=True)
        self.run_ok("new", "ref", "Maker manual", "--kind", "authority", "--file", str(manual), "--outside")
        card = (self.vault / "07-library/REF-002-maker-manual.md").read_text()
        self.assertIn("store: outside", card)
        self.assertIn(f"- v1 · outside: {manual.resolve()} · sha256 ", card)
        self.assertFalse((self.vault / "07-library/files/REF-002").exists())
        self.assertIn("REF-002 Maker manual: no outline", self.run_ok("status"))
        self.assertEqual(self.run_cmd("new", "ref", "X", "--kind", "manual").returncode, 2)
        self.assertEqual(self.run_cmd("new", "uc", "X", "--revision", "1").returncode, 2)

    def test_the_build_pack_carries_the_clients_template(self):
        self.new("feature", "Slot Booking")
        self.new("int", "Kickoff")
        self.run_ok("new", "ref", "Template", "--kind", "client", "--file", str(self.workbook()), "--feature", "slot-booking")
        self.outline(self.vault / "07-library/REF-001-template.md")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "| S1 | | | |", "| S1 | a | b | INT-001 #1 |")
        self.run_ok("approve", "UC-001", "--by", "Nam")
        self.run_ok("pack", "slot-booking")
        pack = self.vault / "05-handoff/slot-booking"
        self.assertTrue((pack / "references/REF-001/Defect report.xlsx").is_file())
        self.assertIn("| Defects | one row per defect | sheet Defects |", (pack / "references.md").read_text())
        self.assertIn("`references.md`", (pack / "README.md").read_text())


    # ---------- change requests: the text the client has not agreed sits beside the live file ----------

    def request_vault(self):
        """UC-001 approved and live with two steps; CR-001 and CR-002 each propose a change to it."""
        self.new("feature", "Slot Booking")
        self.note = self.new("int", "Kickoff")
        self.add_signal(self.note, '| 1 | requirement | Book | SRC-1: "book" | slot-booking | drafted | CR-001 · UC-001 S1 |')
        self.uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(self.uc, "| S1 | | | |", "| S1 | picks a day | shows slots | INT-001 #1 |\n| S2 | picks a slot | books it | INT-001 #1 |")
        self.run_ok("approve", "UC-001", "--by", "An")
        self.run_ok("built", "slot-booking")
        self.agreed = self.uc.read_text()
        self.cr = self.new("cr", "Pay when booking", "--from", "INT-001")
        self.new("cr", "Limit per member", "--from", "INT-001")
        self.run_ok("change", "CR-001", "open", "UC-001")
        self.run_ok("change", "CR-002", "open", "UC-001")
        self.p1 = self.vault / "09-changes/CR-001/UC-001.md"
        self.p2 = self.vault / "09-changes/CR-002/UC-001.md"
        self.edit(self.p1, "| books it |", "| books it and takes the payment |")
        self.edit(self.p2, "| shows slots |", "| shows at most three slots |")  # the step next to the one CR-001 changes

    def test_the_agent_opens_a_request_and_the_live_file_is_not_touched(self):
        self.request_vault()
        self.assertEqual(self.cr.name, "CR-001-pay-when-booking.md")
        self.assertIn("sources: [INT-001]", self.cr.read_text())
        self.assertIn("changes: [UC-001@1]", self.cr.read_text())
        self.assertEqual(self.uc.read_text(), self.agreed)
        self.assertIn("not agreed by the client", self.p1.read_text())
        out = self.run_ok("status")
        self.assertIn("CR-001 Pay when booking: changes 1 file(s), adds 0 — its estimate: UC-001 not counted", out)
        self.assertNotIn("ERROR", self.run_ok("check"))
        self.run_ok("pack", "slot-booking")  # the live use case is still approved, so it is still handed over
        self.assertIn("CR-001 Pay when booking — a change request on UC-001 that the client has not agreed yet",
                      (self.vault / "05-handoff/slot-booking/open-items.md").read_text())
        card = self.run_ok("card", "CR-001")
        self.assertIn("  - | S2 | picks a slot | books it | INT-001 #1 |", card)
        self.assertIn("  + | S2 | picks a slot | books it and takes the payment | INT-001 #1 |", card)

    def test_a_draft_that_was_never_agreed_is_changed_in_place(self):
        self.request_vault()
        self.new("uc", "Cancel a booking", "--feature", "slot-booking")
        result = self.run_cmd("change", "CR-001", "open", "UC-002")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no agreed text to protect", result.stderr)

    def test_a_rejected_request_leaves_nothing_to_undo(self):
        self.request_vault()
        rule = self.new("br", "Payment is taken at booking", "--feature", "slot-booking", "--change", "CR-001")
        self.assertIn("adds: [BR-001]", self.cr.read_text())
        self.assertEqual(self.run_cmd("approve", "BR-001", "--by", "An").returncode, 1)  # it waits for the request
        self.run_ok("size", "UC-001", "--request", "CR-001", "--added", "1", "--changed", "1", "--removed", "0")
        self.assertEqual(self.run_cmd("change", "CR-001", "reject").returncode, 2)  # no reason given
        out = self.run_ok("change", "CR-001", "reject", "--why", "too costly, INT-001 #1")
        self.assertIn("removed: BR-001", out)
        self.assertIn("signals set to rejected: INT-001 #1", out)
        self.assertEqual(self.uc.read_text(), self.agreed)
        self.assertIn("status: removed", rule.read_text())
        self.assertIn("status: rejected", self.cr.read_text())
        self.assertIn("| rejected | CR-001 · UC-001 S1 |", self.note.read_text())
        self.assertTrue(self.p1.is_file())  # kept, in case the client asks again
        self.assertIn("| CR-001 · UC-001 from v1 |", (self.vault / "06-estimates/slot-booking.md").read_text())
        self.assertIn("| taken out |", (self.vault / "06-estimates/slot-booking.md").read_text())
        self.assertEqual(self.run_cmd("change", "CR-001", "reject", "--why", "again").returncode, 1)
        self.assertNotIn("ERROR", self.run_ok("check"))

    def test_two_requests_on_one_use_case_are_approved_apart(self):
        self.request_vault()
        out = self.run_ok("approve", "CR-002", "--by", "An")
        self.assertIn("CR-002 approved by An: 1 file(s) changed", out)
        text = self.uc.read_text()
        for line in ("version: 2", "status: approved", "approved_version: 2", "shows at most three slots",
                     "| books it |", "CR-002 agreed by the client: Limit per member"):
            self.assertIn(line, text)
        self.assertNotIn("takes the payment", text)
        self.assertTrue((self.vault / "08-history/UC-001@2.md").is_file())
        self.assertIn("CR-001: UC-001 changed after the proposal was written", self.run_ok("status"))
        self.run_ok("approve", "CR-001", "--by", "An")  # the step next to it: no clash
        text = self.uc.read_text()
        for line in ("version: 3", "approved_version: 3", "shows at most three slots", "books it and takes the payment"):
            self.assertIn(line, text)
        self.run_ok("built", "CR-001")
        self.assertIn("built_version: 3", self.uc.read_text())
        self.assertIn("status: built", self.cr.read_text())
        self.assertNotIn("ERROR", self.run_ok("check"))

    def test_two_requests_that_change_the_same_step_are_not_merged(self):
        self.request_vault()
        self.edit(self.p2, "| books it |", "| books it for one hour |")
        self.run_ok("approve", "CR-001", "--by", "An")
        before = self.uc.read_text()
        result = self.run_cmd("approve", "CR-002", "--by", "An")
        self.assertEqual(result.returncode, 1)
        self.assertIn("UC-001: the live text and the request changed the same lines", result.stderr)
        self.assertIn("books it for one hour", result.stdout)
        self.assertEqual(self.uc.read_text(), before)  # all or nothing
        self.assertIn("status: proposed", (self.vault / "09-changes/CR-002-limit-per-member.md").read_text())
        self.assertEqual(self.run_cmd("change", "CR-002", "sync").returncode, 1)
        self.edit(self.p2, "| books it for one hour |", "| books it and takes the payment |")  # a person settled it
        self.run_ok("change", "CR-002", "sync")
        self.assertIn("base_version: 2", self.p2.read_text())
        self.assertIn("revision: 2", self.p2.read_text())
        self.run_ok("approve", "CR-002", "--by", "An")
        self.assertIn("shows at most three slots", self.uc.read_text())

    def test_an_agreed_clarification_goes_in_while_a_request_waits(self):
        self.request_vault()
        self.edit(self.uc, "- **Goal:**", "- **Goal:** a slot is booked")
        self.edit(self.uc, "\nversion: 1", "\nversion: 2")
        self.run_ok("approve", "UC-001", "--by", "An")
        self.run_ok("change", "CR-001", "reject", "--why", "no, INT-001 #1")
        self.assertIn("- **Goal:** a slot is booked", self.uc.read_text())  # the rejection took nothing with it
        self.run_ok("approve", "CR-002", "--by", "An")
        for line in ("- **Goal:** a slot is booked", "shows at most three slots", "version: 3"):
            self.assertIn(line, self.uc.read_text())

    def test_a_request_is_sized_by_request_and_totalled_over_features(self):
        self.request_vault()
        (self.vault / "rate.md").write_text("---\nhours_per_cfp: [2]\ncomplexity_factors: [0.8, 1, 1.5, 2]\n---\n")
        self.env = {"BIGIN_ESTIMATE": str(self.vault / "rate.md")}
        self.new("feature", "Members")
        other = self.new("uc", "Join", "--feature", "members")
        self.edit(other, "| S1 | | | |", "| S1 | signs up | makes the account | INT-001 #1 |")
        self.run_ok("approve", "UC-002", "--by", "An")
        self.run_ok("built", "members")
        self.run_ok("change", "CR-001", "open", "UC-002")
        self.edit(self.vault / "09-changes/CR-001/UC-002.md", "| makes the account |", "| makes the account and asks for a card |")
        self.run_ok("size", "UC-001", "--request", "CR-001", "--added", "2", "--changed", "1", "--removed", "0", "--complexity", "high")
        self.run_ok("size", "UC-002", "--request", "CR-001", "--added", "1", "--changed", "0", "--removed", "0")
        self.run_ok("size", "UC-001", "--request", "CR-002", "--added", "0", "--changed", "1", "--removed", "0")
        text = (self.vault / "06-estimates/slot-booking.md").read_text()
        self.assertIn("| CR-001 · UC-001 from v1 | proposed, r1 | 2 | 1 |  | 0 |  | 3 | 3 | r1 | high r1 | 9 (9 to 9) |", text)
        self.assertIn("| CR-002 · UC-001 from v1 | proposed, r1 | 0 | 1 |", text)
        self.assertIn("| UC-001 Book a slot | approved v1 · built |", text)  # the use case itself is not work to do
        out = self.run_ok("change", "CR-001")
        self.assertIn("Total over 2 feature(s): 4 CFP — about 11 hours, from 11 to 11", out)
        self.edit(self.p1, "revision: 1", "revision: 2")  # the proposed text was edited after the count
        self.assertTrue(self.size("slot-booking")["changes"][0]["stale"])
        self.assertIn("its estimate: UC-001 not counted", self.run_ok("status"))

    def test_a_question_on_a_request_does_not_hold_the_agreed_file(self):
        self.request_vault()
        self.edit(self.cr, "## Open questions\n", "## Open questions\n\n- [ ] Q: Pay by card only? (owner: client) (ref: UC-001)\n  A:\n")
        self.assertNotIn("a question in CR-001 is about it", self.run_ok("check"))
        self.assertIn("UC-001", self.run_ok("status").split("stories —")[1])  # its stories do not wait for the request
        self.assertIn("CR-001 Pay when booking: changes 1 file(s), adds 0 — an open question", self.run_ok("status"))
        self.assertEqual(self.run_cmd("approve", "CR-001", "--by", "An").returncode, 1)  # the request itself is held

    def test_a_question_asked_after_approval_holds_the_stories(self):
        self.request_vault()
        self.assertIn("UC-001", self.run_ok("status").split("stories —")[1])
        self.edit(self.note, "## Open questions\n", "## Open questions\n\n- [ ] Q: Should it also show the price? (owner: team) (ref: UC-001)\n  A:\n")
        self.assertNotIn("stories —", self.run_ok("status"))

    def test_a_request_the_client_answered_waits_for_a_person(self):
        self.request_vault()
        self.run_ok("size", "UC-001", "--request", "CR-001", "--added", "1", "--changed", "0", "--removed", "0")
        self.assertIn("waits for the client's answer", self.run_ok("change"))
        self.edit(self.cr, "## Decision\n", "## Decision\n\nYes: \"go ahead\" (INT-001 #1)\n")
        self.assertIn("waits for action on the client's answer — a yes: a person approves (/bigin-ba:approve CR-001)", self.run_ok("change"))
        self.run_ok("change", "CR-001", "reject", "--why", "changed their mind, INT-001 #1")
        self.assertIn("UC-001 change: 1 CFP, priced as 1 — taken out", self.run_ok("change", "CR-001"))

    def test_a_design_names_the_request_it_was_built_from(self):
        self.request_vault()
        ux = self.new("ux", "Booking screens", "--feature", "slot-booking")
        self.edit(ux, "built_from: []", "built_from: [UC-001@CR-001]")
        self.assertNotIn("ERROR", self.run_ok("check", "UX-001"))
        self.run_ok("change", "CR-001", "reject", "--why", "no, INT-001 #1")
        self.assertIn("UX-001 was built from UC-001@CR-001; CR-001 is rejected", self.run_ok("status"))

    def test_a_change_written_in_place_is_moved_under_a_request(self):
        self.built_vault()
        self.change()
        self.run_ok("size", "UC-001", "--added", "1", "--changed", "0", "--removed", "0", "--cfp", "10")
        self.new("cr", "A note on the booking", "--from", "INT-001")
        out = self.run_ok("change", "CR-001", "adopt", "UC-001")
        self.assertIn("UC-001: version 3 holds the text of version 1 again", out)
        text = self.uc.read_text()
        for line in ("version: 3", "status: approved", "approved_version: 3", "restored: v1 as v3"):
            self.assertIn(line, text)
        self.assertNotIn("adds a note", text)
        self.assertIn("adds a note", (self.vault / "09-changes/CR-001/UC-001.md").read_text())
        self.assertIn("| CR-001 · UC-001 from v3 | proposed, r1 | 1 | 0 |", self.sheet.read_text())
        self.assertNotIn("| UC-001 from v1 |", self.sheet.read_text())
        self.run_ok("approve", "CR-001", "--by", "An")
        self.assertIn("adds a note", self.uc.read_text())
        self.assertNotIn("ERROR", self.run_ok("check"))

    def test_restore_puts_back_what_is_live_when_nothing_was_approved(self):
        self.new("feature", "Slot Booking")
        self.new("int", "Kickoff")
        self.new("int", "Call")
        uc = self.new("uc", "Book a slot", "--feature", "slot-booking")
        self.edit(uc, "| S1 | | | |", "| S1 | picks a day | shows slots | INT-001 #1 |")
        self.run_ok("built", "UC-001", "--version", "1")  # live on a person's word, never approved
        self.edit(uc, "| INT-001 #1 |", "| INT-001 #1 |\n| S2 | adds a note | saves it | INT-002 #1 |")
        self.edit(uc, "\nversion: 1", "\nversion: 2")
        uc.write_text(uc.read_text() + "- v2 (2026-12-01) — a note on the booking (INT-002 #1)\n")
        out = self.run_ok("restore", "UC-001", "--why", "the client said no, INT-002 #2")
        self.assertIn("the text of version 1, the one in production", out)
        text = uc.read_text()
        for line in ("version: 3", "status: draft", "restored: v1 as v3", "built_version: 1"):
            self.assertIn(line, text)
        self.assertNotIn("adds a note", text)

    def test_restore_refuses_to_take_out_the_work_of_two_sources(self):
        self.built_vault()
        self.new("int", "Call")
        self.change()
        self.uc.write_text(self.uc.read_text() + "- v2 (2026-12-01) — a note (INT-001 #1); the price is shown (INT-002 #3)\n")
        result = self.run_cmd("restore", "UC-001", "--why", "no, INT-001 #2")
        self.assertEqual(result.returncode, 1)
        self.assertIn("changed by more than one source since version 1 (INT-001, INT-002)", result.stderr)
        self.run_ok("restore", "UC-001", "--all", "--why", "no to both, INT-001 #2")

    def test_the_summary_of_two_edits_is_not_merged_by_line(self):
        self.request_vault()
        self.edit(self.uc, "## Summary\n", "## Summary\n\nA member books a slot.\n")
        self.edit(self.uc, "\nversion: 1", "\nversion: 2")
        self.run_ok("approve", "UC-001", "--by", "An")
        self.edit(self.p1, "## Summary\n", "## Summary\n\nA member books a slot and pays.\n")
        out = self.run_ok("approve", "CR-001", "--by", "An")
        self.assertIn("both texts rewrote the summary", out)
        self.assertIn("A member books a slot and pays.", self.uc.read_text())
        self.assertNotIn("A member books a slot.\n", self.uc.read_text())


class TemplateCase(unittest.TestCase):
    def test_the_code_is_layered_with_no_circle(self):
        lib = BIGIN.parent.parent / "lib" / "biginlib"
        layers = re.findall(r'^    "(\w+)",', (lib / "__init__.py").read_text(), re.M)
        self.assertEqual(sorted(layers), sorted(p.stem for p in lib.glob("*.py") if p.stem != "__init__"))
        for i, name in enumerate(layers):
            text = (lib / f"{name}.py").read_text()
            self.assertTrue(text.startswith('"""'), f"{name}.py says what it is for in its first line")
            for used in re.findall(r"^from \.(\w+) import", text, re.M):
                self.assertLess(layers.index(used), i, f"{name}.py imports from {used}.py, which is above it")

    def test_skills_point_at_real_files(self):
        root = BIGIN.parent.parent
        for skill in root.glob("skills/*/SKILL.md"):
            text = skill.read_text()
            self.assertTrue(text.startswith("---\nname: " + skill.parent.name + "\n"), skill)
            self.assertLess(len(text.splitlines()), 120, skill)
            for link in re.findall(r"\]\(([\w.-]+\.md)\)", text):
                self.assertTrue((skill.parent / link).exists(), f"{skill}: {link}")
            for ref in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text):
                self.assertTrue((root / ref).exists(), f"{skill}: {ref}")


if __name__ == "__main__":
    unittest.main()
