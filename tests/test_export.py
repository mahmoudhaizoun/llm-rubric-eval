import pytest

from rubric_eval.agreement import read_csv
from rubric_eval.export import LABEL_FIELDS, has_human_grades, main, write_csv


def row(human):
    return {**dict.fromkeys(LABEL_FIELDS, "é"), "human": human}


def test_csv_round_trip_keeps_accents(tmp_path):
    path = tmp_path / "to_label.csv"
    write_csv(path, LABEL_FIELDS, [row("PASS")])
    assert read_csv(path) == [row("PASS")]


def test_export_does_not_overwrite_human_grades(tmp_path):
    path = tmp_path / "to_label.csv"
    assert not has_human_grades(path)
    write_csv(path, LABEL_FIELDS, [row("")])
    assert not has_human_grades(path)
    write_csv(path, LABEL_FIELDS, [row(""), row("FAIL")])
    before = path.read_bytes()
    with pytest.raises(SystemExit):
        main(["any.eval", "--out-dir", str(tmp_path)])
    assert path.read_bytes() == before
