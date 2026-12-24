"""Tests of the metric code with clearly fake predictions. These numbers prove the counting
works. They say nothing about the real model."""

from eval.metrics import group_cells, normalise_labels, report, to_markdown


def resp(words, findings=()):
    return {"words": [{"index": i, "status": s} for i, s in enumerate(words)],
            "findings": [{"word_index": f[0], "error_type": f[1]} for f in findings]}


def test_detected_missed_unsure_and_not_checked_are_counted_separately():
    labels = [{"type": "substitution", "word_index": 0, "letter": "ح"}]
    recs = [
        ("man", labels, resp(["error", "checked_ok"], [(0, "substitution")])),   # detected
        ("man", labels, resp(["checked_ok", "checked_ok"])),                    # missed
        ("man", labels, resp(["unsure", "checked_ok"])),                        # unsure
        ("man", labels, resp(["not_checked", "not_checked"])),                  # not checked
    ]
    cells = group_cells(recs)
    c = cells[("type:substitution", "man")]
    assert (c.labelled, c.detected, c.missed, c.unsure, c.not_checked) == (4, 1, 1, 1, 1)
    s = c.summary(min_n=30)
    assert s["detection_rate"] == 0.25
    assert s["miss_rate"] == 0.25
    assert s["low_sample"] is True


def test_wrong_error_type_on_the_right_word_is_not_a_detection():
    labels = [{"type": "vowel", "word_index": 1, "letter": "ب"}]
    recs = [("woman", labels, resp(["checked_ok", "error"], [(1, "substitution")]))]
    c = group_cells(recs)[("type:vowel", "woman")]
    assert c.detected == 0 and c.missed == 1


def test_false_reject_on_correct_recordings():
    recs = [
        ("child", [], resp(["checked_ok", "error", "checked_ok", "checked_ok"])),
        ("child", "correct", resp(["checked_ok"] * 4)),
        ("child", [], resp(["unsure", "checked_ok", "checked_ok", "checked_ok"])),
    ]
    c = group_cells(recs)[("all", "child")]
    assert c.correct_recordings == 3
    assert c.correct_words == 12
    assert c.false_reject_words == 1
    assert c.correct_recordings_with_false_reject == 1
    assert c.correct_unsure_words == 1
    s = c.summary(min_n=30)
    assert s["false_reject_word_rate"] == 1 / 12
    assert s["false_reject_recording_rate"] == 1 / 3


def test_no_data_is_reported_as_no_data_not_zero():
    rep = report([("man", [], resp(["checked_ok"]))], min_n=30)
    md = to_markdown(rep)
    assert "no data" in md
    assert rep["rows"]["type:vowel"]["man"]["detection_rate"] is None


def test_normalise_labels_rejects_unknown_type():
    try:
        normalise_labels([{"type": "accent", "word_index": 0}])
    except ValueError:
        return
    raise AssertionError("unknown error type was accepted")


def test_normalise_labels_accepts_correct_forms():
    assert normalise_labels("correct") == []
    assert normalise_labels([]) == []
    assert normalise_labels([{"type": "madd", "word_index": 2, "letter": "ا"}])[0]["word_index"] == 2
