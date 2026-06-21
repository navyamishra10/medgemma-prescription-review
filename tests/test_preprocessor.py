from PIL import Image
from app.preprocessor import ImagePreprocessor, PreprocessConfig


def make_image(w: int = 800, h: int = 1000) -> Image.Image:
    return Image.new("RGB", (w, h), color=(200, 200, 200))


def test_output_is_pil_image():
    img = ImagePreprocessor().process(make_image())
    assert isinstance(img, Image.Image)


def test_no_resize_when_within_limits():
    img = make_image(800, 1000)
    out = ImagePreprocessor().process(img)
    assert out.size == (800, 1000)


def test_resize_large_image():
    img = make_image(2000, 3000)
    out = ImagePreprocessor().process(img)
    assert out.size[0] <= 1024
    assert out.size[1] <= 1280


def test_resize_preserves_aspect_ratio():
    img = make_image(2000, 1000)
    out = ImagePreprocessor().process(img)
    original_ratio = 2000 / 1000
    out_ratio = out.size[0] / out.size[1]
    assert abs(original_ratio - out_ratio) < 0.01


def test_grayscale_output_is_rgb():
    config = PreprocessConfig(grayscale=True)
    img = ImagePreprocessor(config).process(make_image())
    assert img.mode == "RGB"


def test_grayscale_pixels_are_grey():
    config = PreprocessConfig(grayscale=True, autocontrast=False,
                              enhance_contrast=1.0, enhance_brightness=1.0)
    img = make_image()
    out = ImagePreprocessor(config).process(img)
    r, g, b = out.getpixel((10, 10))
    assert r == g == b


def test_custom_max_size():
    config = PreprocessConfig(max_width=512, max_height=512)
    img = make_image(1000, 1000)
    out = ImagePreprocessor(config).process(img)
    assert out.size[0] <= 512
    assert out.size[1] <= 512


def test_processes_real_fixture():
    from pathlib import Path
    fixture = Path("fixtures/images/sample_prescription_01.png")
    img = Image.open(fixture).convert("RGB")
    out = ImagePreprocessor().process(img)
    assert out.size[0] <= 1024
    assert out.size[1] <= 1280
