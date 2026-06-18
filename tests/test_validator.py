import pytest

from schemakit import Column, Schema, validate_rows, validate_csv


def _schema():
    return Schema([
        Column("id", type="int", required=True, minimum=1),
        Column("age", type="int", required=False, minimum=0, maximum=120),
        Column("email", pattern=r"[^@]+@[^@]+\.[^@]+"),
        Column("status", allowed=["active", "closed"]),
    ])


def test_clean_rows_pass():
    rows = [{"id": "1", "age": "30", "email": "a@b.com", "status": "active"}]
    assert validate_rows(rows, _schema()) == []


def test_invalid_int():
    rows = [{"id": "abc", "age": "30", "email": "a@b.com", "status": "active"}]
    errs = validate_rows(rows, _schema())
    assert any(e.column == "id" and "valid int" in e.message for e in errs)


def test_required_missing():
    rows = [{"id": "", "age": "30", "email": "a@b.com", "status": "active"}]
    errs = validate_rows(rows, _schema())
    assert any(e.column == "id" and "required" in e.message for e in errs)


def test_optional_empty_is_ok():
    rows = [{"id": "1", "age": "", "email": "a@b.com", "status": "active"}]
    assert validate_rows(rows, _schema()) == []


def test_below_minimum():
    rows = [{"id": "0", "age": "30", "email": "a@b.com", "status": "active"}]
    errs = validate_rows(rows, _schema())
    assert any(e.column == "id" and "minimum" in e.message for e in errs)


def test_above_maximum():
    rows = [{"id": "1", "age": "200", "email": "a@b.com", "status": "active"}]
    errs = validate_rows(rows, _schema())
    assert any(e.column == "age" and "maximum" in e.message for e in errs)


def test_allowed_set():
    rows = [{"id": "1", "age": "30", "email": "a@b.com", "status": "pending"}]
    errs = validate_rows(rows, _schema())
    assert any(e.column == "status" and "allowed" in e.message for e in errs)


def test_regex_pattern():
    rows = [{"id": "1", "age": "30", "email": "not-an-email", "status": "active"}]
    errs = validate_rows(rows, _schema())
    assert any(e.column == "email" and "pattern" in e.message for e in errs)


def test_missing_column_in_row():
    rows = [{"id": "1", "age": "30", "status": "active"}]  # no email key
    errs = validate_rows(rows, _schema())
    assert any(e.column == "email" and "missing" in e.message for e in errs)


def test_row_numbers_are_one_based():
    rows = [
        {"id": "1", "age": "30", "email": "a@b.com", "status": "active"},
        {"id": "bad", "age": "30", "email": "a@b.com", "status": "active"},
    ]
    errs = validate_rows(rows, _schema())
    assert errs and errs[0].row == 2


def test_multiple_errors_per_cell_and_row():
    rows = [{"id": "0", "age": "999", "email": "x", "status": "nope"}]
    errs = validate_rows(rows, _schema())
    cols = {e.column for e in errs}
    assert {"id", "age", "email", "status"}.issubset(cols)


def test_unknown_type_rejected():
    with pytest.raises(ValueError):
        Column("x", type="decimal")


def test_validate_csv(tmp_path):
    p = tmp_path / "data.csv"
    p.write_text(
        "id,age,email,status\n"
        "1,30,a@b.com,active\n"
        "2,,bad,closed\n",
        encoding="utf-8",
    )
    errs = validate_csv(str(p), _schema())
    # row 2 has a bad email but empty age is fine (optional).
    assert any(e.row == 2 and e.column == "email" for e in errs)
    assert not any(e.column == "age" for e in errs)


def test_validate_csv_missing_header(tmp_path):
    p = tmp_path / "data.csv"
    p.write_text("id,age\n1,30\n", encoding="utf-8")
    errs = validate_csv(str(p), _schema())
    assert any(e.row == 0 and e.column == "email" for e in errs)
