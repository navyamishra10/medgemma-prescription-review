from pathlib import Path
from string import Template

PROMPTS_DIR = Path(__file__).parent
NO_TEXT_PLACEHOLDER = "[No text provided - image input only]"


def load_prompt_template(name: str) -> str:
    """Read a prompt template file from the prompts directory."""
    path = PROMPTS_DIR / name
    return path.read_text(encoding="utf-8")


def render_extraction_prompt(source_text: str | None, template_name: str = "extraction_v1.txt") -> str:
    """Render the extraction prompt template with the given source text."""
    template_str = load_prompt_template(template_name)
    text = source_text.strip() if source_text else NO_TEXT_PLACEHOLDER
    return Template(template_str).substitute(source_text=text)
