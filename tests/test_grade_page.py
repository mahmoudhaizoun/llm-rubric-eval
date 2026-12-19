import json

from rubric_eval.export import LABEL_FIELDS
from rubric_eval.grade_page import build_page


def test_answers_cannot_break_out_of_the_data_block():
    row = {**dict.fromkeys(LABEL_FIELDS, "x"), "response": "</script><script>alert(1)</script>"}
    page = build_page([row], "k")
    assert "alert(1)</script>" not in page
    data = page.split('id="data">')[1].split("</script>")[0]
    assert json.loads(data)["rows"] == [row]
