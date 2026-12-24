from types import SimpleNamespace

import pytest
from quran_transcript import Aya

from app.analysis import analyse, build_reference, classify, moshaf_for
from app.config import Settings

SETTINGS = Settings()


@pytest.fixture(scope="module")
def ref():
    return build_reference(1, 2, 3, moshaf_for(SETTINGS))


def test_reference_text_is_unmodified(ref):
    expected = Aya(1, 2).get().uthmani + " " + Aya(1, 3).get().uthmani
    assert ref.uthmani == expected
    assert [w.text for w in ref.words[:4]] == Aya(1, 2).get().uthmani.split(" ")
    assert [w.ayah for w in ref.words] == [2, 2, 2, 2, 3, 3]


def test_perfect_prediction_is_all_checked_ok(ref):
    out = analyse(ref, ref.phonetic, [0.95] * len(ref.phonetic), SETTINGS, quiet=False)
    assert out["findings"] == []
    assert {w["status"] for w in out["words"]} == {"checked_ok"}


def test_substitution_is_an_error_on_the_right_word(ref):
    pr = ref.phonetic
    k = pr.index("ح")  # the letter of word 0
    pred = pr[:k] + "ه" + pr[k + 1:]
    probs = [0.95] * len(pred)
    out = analyse(ref, pred, probs, SETTINGS, quiet=False)
    assert len(out["findings"]) == 1
    f = out["findings"][0]
    assert f["word_index"] == 0
    assert f["letter"] == "ح"
    assert f["error_type"] == "substitution"
    assert f["confidence"] == pytest.approx(0.95)
    assert out["words"][0]["status"] == "error"
    assert out["words"][1]["status"] == "checked_ok"


def test_low_confidence_difference_is_unsure_not_error(ref):
    pr = ref.phonetic
    k = pr.index("ح")
    pred = pr[:k] + "ه" + pr[k + 1:]
    probs = [0.3] * len(pred)  # the model is not sure about the spot
    out = analyse(ref, pred, probs, SETTINGS, quiet=False)
    assert out["words"][0]["status"] == "unsure"
    assert out["words"][0]["message"] == "غير متأكد، أعد القراءة"


def test_trailing_unheard_words_are_not_checked(ref):
    pr = ref.phonetic
    pred = pr[:-12]  # audio stopped early
    out = analyse(ref, pred, [0.9] * len(pred), SETTINGS, quiet=False)
    statuses = [w["status"] for w in out["words"]]
    assert statuses[-1] == "not_checked"
    assert "checked_ok" not in statuses[-1:]
    assert all(s != "checked_ok" for s in statuses[-2:])


def test_missing_audio_never_reports_checked_ok(ref):
    out = analyse(ref, "", [], SETTINGS, quiet=False)
    assert {w["status"] for w in out["words"]} == {"not_checked"}
    assert out["findings"] == []


def test_quiet_audio_turns_ok_words_into_unsure(ref):
    out = analyse(ref, ref.phonetic, [0.95] * len(ref.phonetic), SETTINGS, quiet=True)
    assert {w["status"] for w in out["words"]} == {"unsure"}


def test_low_mean_probability_turns_ok_words_into_unsure(ref):
    out = analyse(ref, ref.phonetic, [0.2] * len(ref.phonetic), SETTINGS, quiet=False)
    assert "checked_ok" not in {w["status"] for w in out["words"]}


def test_confidence_uses_probability_at_the_spot(ref):
    pr = ref.phonetic
    k = pr.index("ح")
    pred = pr[:k] + "ه" + pr[k + 1:]
    probs = [0.1] * len(pred)
    probs[k] = 0.8
    probs[k + 1] = 0.8  # the spoken sound is letter + vowel, so both characters count
    out = analyse(ref, pred, probs, SETTINGS, quiet=False)
    assert out["findings"][0]["confidence"] == pytest.approx(0.8)


def _err(error_type, speech, names=(), tashkeel=None):
    rules = [SimpleNamespace(name=SimpleNamespace(en=n)) for n in names]
    return SimpleNamespace(error_type=error_type, speech_error_type=speech, ref_tajweed_rules=rules,
                           inserted_tajweed_rules=[], replaced_tajweed_rules=[], missing_tajweed_rules=[],
                           expected_tashkeel=tashkeel, predicted_tashkeel=None)


@pytest.mark.parametrize("err, expected", [
    (_err("normal", "replace"), "substitution"),
    (_err("normal", "delete"), "deletion"),
    (_err("normal", "insert"), "insertion"),
    (_err("tashkeel", "replace", tashkeel="fatha"), "vowel"),
    (_err("tajweed", "replace", ["Aared Madd"]), "madd"),
    (_err("tajweed", "replace", ["Monfasel Madd"]), "madd"),
    (_err("tajweed", "replace", ["Qalqalah"]), "tajweed"),
    (_err("tajweed", "replace", ["Ghonna"]), "tajweed"),
])
def test_error_type_mapping(err, expected):
    assert classify(err)[0] == expected


def test_madd_count_setting_is_passed_through():
    mo = moshaf_for(Settings(), {"madd_aared_len": 2})
    assert mo.madd_aared_len == 2
    assert moshaf_for(Settings()).madd_aared_len == 4


def test_longer_madd_at_the_end_does_not_turn_unheard_words_into_errors(ref):
    """The audio covers only the first ayah, and its last madd is read longer than the
    reference. The words of the next ayah were not heard: they must not become errors."""
    end_of_first_ayah = ref.words[3].ph_end
    pred = ref.phonetic[:end_of_first_ayah - 2] + "ۦۦۦۦ"
    out = analyse(ref, pred, [0.9] * len(pred), SETTINGS, quiet=False)
    statuses = {w["index"]: w["status"] for w in out["words"]}
    assert statuses[4] in ("unsure", "not_checked")  # straddles the end of the heard part
    assert statuses[5] == "not_checked"
    assert all(f["word_index"] < 4 for f in out["findings"])


def test_madd_at_the_end_of_a_middle_ayah_is_unsure_not_error(ref):
    """Reader pauses after ayah 2 and reads its last madd longer. The reference joins
    ayat, so this is not a sure error: the word is shown as unsure."""
    pr = ref.phonetic
    k = pr.index("ۦۦ", ref.words[3].ph_start)  # the madd at the end of word 3 (ayah 2)
    pred = pr[:k] + "ۦۦۦۦ" + pr[k + 2:]
    out = analyse(ref, pred, [0.95] * len(pred), SETTINGS, quiet=False)
    w3 = next(w for w in out["words"] if w["index"] == 3)
    assert any(f["error_type"] == "madd" and f["word_index"] == 3 for f in out["findings"])
    assert w3["status"] == "unsure"
