from app.prompts import load_prompt_template, render_extraction_prompt, NO_TEXT_PLACEHOLDER

def test_load_template():
    template = load_prompt_template("extraction_v1.txt")
    assert "$source_text" in template

def test_render_with_text():
    result = render_extraction_prompt("Take Amoxicillin 500mg daily")
    assert "Amoxicillin" in result
    assert "$source_text" not in result


def test_render_no_text():
    result = render_extraction_prompt(None)
    assert NO_TEXT_PLACEHOLDER in result


def test_render_minimal_template():
    result = render_extraction_prompt("Ibuprofen 400mg", template_name="extraction_v1_minimal.txt")
    assert "Ibuprofen" in result
    assert "$source_text" not in result

    