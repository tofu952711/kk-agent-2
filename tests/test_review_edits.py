"""Review edit failures preserve drafts and do not discard independent corrections."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("review_edits", Path(__file__).resolve().parents[1] / "kkagent_bridge/b_review.py")
review_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review_module)


def edit(old, new, segment=1):
    return {"segment_index": segment, "old": old, "new": new, "reason": "修正"}


class ReviewEditsTests(unittest.TestCase):
    def apply(self, text, edits):
        draft = [{"text": text}]
        original = copy.deepcopy(draft)
        review = {"edits": edits}
        result = review_module.apply_review(draft, review)[0]
        self.assertEqual(draft, original)
        self.assertEqual(review["applied_edits"], result["review_edits"])
        return result, review

    def test_missing_character_does_not_discard_other_edit(self):
        result, review = self.apply("语气从轻描淡写转到摇头摆手。右手拿袋。", [
            edit("语气从轻描淡写到摇头摆手。", "语气坚定。"),
            edit("右手拿袋。", "左手拿袋。")])
        self.assertEqual(result["text"], "语气从轻描淡写转到摇头摆手。左手拿袋。")
        self.assertEqual(review["skipped_edits"][0]["edit_index"], 1)
        self.assertEqual(result["review_skipped_edits"], 1)

    def test_ambiguous_text_preserved(self):
        result, review = self.apply("举袋。举袋。停下。", [edit("举袋。", "放袋。"), edit("停下。", "微笑。")])
        self.assertEqual(result["text"], "举袋。举袋。微笑。")
        self.assertEqual(len(review["skipped_edits"]), 1)

    def test_overlapping_edit_skipped(self):
        result, review = self.apply("左手举袋，右手持条。", [edit("左手举袋", "左手放袋"), edit("举袋，右手", "抬手"), edit("持条", "举条")])
        self.assertEqual(result["text"], "左手放袋，右手举条。")
        self.assertEqual(len(review["skipped_edits"]), 1)

    def test_empty_replacement_preserves_draft(self):
        result, review = self.apply("完整正文", [edit("完整正文", "")])
        self.assertEqual(result["text"], "完整正文")
        self.assertEqual(result["review_edits"], 0)

    def test_combined_deletions_cannot_erase_draft(self):
        result, review = self.apply("甲乙", [edit("甲", ""), edit("乙", "")])
        self.assertEqual(result["text"], "甲乙")
        self.assertEqual(result["review_edits"], 0)
        self.assertEqual(len(review["skipped_edits"]), 2)

    def test_noop_does_not_block_real_edit(self):
        result, review = self.apply("左手持袋。", [edit("左手持袋。", "左手持袋。"), edit("左手", "右手")])
        self.assertEqual(result["text"], "右手持袋。")
        self.assertEqual(review["skipped_edits"], [])


if __name__ == "__main__":
    unittest.main()
