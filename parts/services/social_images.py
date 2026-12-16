from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


GOLD = "#d4af37"
LIGHT_GOLD = "#f5d77a"
BLACK = "#090909"
PANEL = "#171717"
WHITE = "#ffffff"
GREY = "#bdbdbd"
WHATSAPP = "+254 713 382 050"
WEBSITE = "dumara.co.ke"


def _font(size, bold=False):
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ]
        if bold else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        ]
    )
    for filename in candidates:
        try:
            return ImageFont.truetype(filename, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _fit_text(draw, text, font, max_width):
    text = str(text or "")
    if draw.textbbox((0, 0), text, font=font)[2] <= max_width:
        return text
    while text and draw.textbbox(
        (0, 0), text + "…", font=font
    )[2] > max_width:
        text = text[:-1].rstrip()
    return text + "…" if text else ""


def _wrapped(draw, text, font, max_width, max_lines=2):
    words = str(text or "").split()
    lines = []
    current = ""

    for word in words:
        candidate = (current + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
            if len(lines) == max_lines:
                break

    if current and len(lines) < max_lines:
        lines.append(_fit_text(draw, current, font, max_width))

    if len(lines) == max_lines and words:
        used = " ".join(lines).replace("…", "").split()
        if len(used) < len(words):
            lines[-1] = _fit_text(draw, lines[-1].rstrip("…") + "…", font, max_width)

    return lines


def _product_photo(part, size):
    photo = Image.new("RGB", size, "#242424")

    if not part.image:
        draw = ImageDraw.Draw(photo)
        draw.text(
            (size[0] // 2, size[1] // 2),
            "D", font=_font(max(36, size[1] // 4), True),
            fill=GOLD, anchor="mm"
        )
        return photo

    try:
        with Image.open(part.image) as original:
            original.load()
            original = ImageOps.exif_transpose(original).convert("RGB")
            fitted = ImageOps.contain(
                original, (size[0] - 32, size[1] - 32)
            )
            x = (size[0] - fitted.width) // 2
            y = (size[1] - fitted.height) // 2
            photo.paste(fitted, (x, y))
    except Exception:
        pass

    return photo


def _paste_dumara_logo(image, position, max_size):
    logo_path = (
        Path(__file__).resolve().parents[2]
        / "media" / "parts" / "dumara_logo_transparent.png"
    )
    if not logo_path.exists():
        return False

    try:
        with Image.open(logo_path) as original:
            logo = original.convert("RGBA")
            bbox = logo.getchannel("A").getbbox()
            if bbox:
                logo = logo.crop(bbox)
            logo.thumbnail(max_size, Image.Resampling.LANCZOS)
            image.paste(logo, position, logo)
        return True
    except Exception:
        return False


def _get_specs(part, limit):
    try:
        specs = part.specifications.all()
        result = []
        for spec in specs:
            name = str(spec.name or "").strip()
            value = str(spec.value or "").strip()
            if name and value:
                result.append((name, value))
            if len(result) >= limit:
                break
        return result
    except Exception:
        return []


def _draw_specs(draw, specs, x, y, max_width, font_size, row_gap=34):
    if not specs:
        return y

    heading_font = _font(font_size, True)
    draw.text((x, y), "PRODUCT SPECIFICATIONS",
              font=heading_font, fill=LIGHT_GOLD)
    y += font_size + 13

    value_font = _font(font_size, False)
    for name, value in specs:
        line = f"{name}: {value}"
        line = _fit_text(draw, line, value_font, max_width)
        draw.text((x, y), line, font=value_font, fill=WHITE)
        y += row_gap

    return y


def render_product_share_image(part, image_format="landscape"):
    portrait = image_format == "portrait"
    width, height = (1080, 1350) if portrait else (1200, 630)

    image = Image.new("RGB", (width, height), BLACK)
    draw = ImageDraw.Draw(image)

    brand = part.brand.name if part.brand else "Automotive Parts"
    name = part.name or "Automotive Part"
    number = part.part_number or ""
    specs = _get_specs(part, 3 if portrait else 2)

    draw.rounded_rectangle(
        (22, 22, width - 22, height - 22),
        radius=28, outline=GOLD, width=4
    )

    _paste_dumara_logo(
        image, (65, 27 if portrait else 25),
        (205 if portrait else 165, 92 if portrait else 75)
    )

    draw.text(
        (width - 65, 67), "PRODUCT SPOTLIGHT",
        font=_font(20 if portrait else 17, True),
        fill=LIGHT_GOLD, anchor="ra"
    )

    draw.line(
        (65, 125 if portrait else 112,
         width - 65, 125 if portrait else 112),
        fill="#65501f", width=3
    )

    if portrait:
        photo_box = (65, 145, width - 65, 635)
        draw.rounded_rectangle(
            photo_box, radius=24, fill=PANEL,
            outline="#51421d", width=3
        )
        image.paste(_product_photo(part, (width - 150, 470)), (75, 155))

        draw.rounded_rectangle(
            (65, 655, width - 65, 1215),
            radius=24, fill="#111111",
            outline="#51421d", width=2
        )

        x, y, max_width = 92, 682, 890

        brand_font = _font(29, True)
        draw.text(
            (x, y), _fit_text(draw, brand.upper(), brand_font, max_width),
            font=brand_font, fill=LIGHT_GOLD
        )
        y += 48

        title_font = _font(43, True)
        for line in _wrapped(draw, name, title_font, max_width, 2):
            draw.text((x, y), line, font=title_font, fill=WHITE)
            y += 53

        y += 7
        draw.text(
            (x, y), "PART NUMBER",
            font=_font(19, True), fill=GREY
        )
        y += 30
        number_font = _font(32, True)
        draw.text(
            (x, y), _fit_text(draw, number, number_font, max_width),
            font=number_font, fill=LIGHT_GOLD
        )
        y += 48

        _draw_specs(draw, specs, x, y, max_width, 20, 30)

        # Contact remains clearly separated from the specifications.
        draw.rounded_rectangle(
            (88, 1128, width - 88, 1185),
            radius=12, fill="#1d2b20", outline="#397a45", width=2
        )
        draw.text(
            (108, 1142), "WHATSAPP",
            font=_font(17, True), fill="#9ee6a9"
        )
        draw.text(
            (width - 108, 1140), WHATSAPP,
            font=_font(25, True), fill=WHITE, anchor="ra"
        )

        draw.line((65, 1240, width - 65, 1240),
                  fill="#806522", width=2)
        draw.text(
            (70, 1260), "QUALITY PARTS - RELIABLE PERFORMANCE",
            font=_font(19, True), fill=WHITE
        )
        draw.text(
            (width - 70, 1300), WEBSITE,
            font=_font(23, True), fill=LIGHT_GOLD, anchor="ra"
        )

    else:
        draw.rounded_rectangle(
            (65, 140, 565, 550), radius=22,
            fill=PANEL, outline="#51421d", width=3
        )
        image.paste(_product_photo(part, (470, 390)), (80, 150))

        x, y, max_width = 620, 150, 510

        brand_font = _font(22, True)
        draw.text(
            (x, y), _fit_text(draw, brand.upper(), brand_font, max_width),
            font=brand_font, fill=GOLD
        )
        y += 48

        title_font = _font(34, True)
        for line in _wrapped(draw, name, title_font, max_width, 2):
            draw.text((x, y), line, font=title_font, fill=WHITE)
            y += 43

        y += 8
        draw.text(
            (x, y), "PART NUMBER",
            font=_font(16, True), fill=GREY
        )
        y += 27
        number_font = _font(24, True)
        draw.text(
            (x, y), _fit_text(draw, number, number_font, max_width),
            font=number_font, fill=LIGHT_GOLD
        )
        y += 39

        _draw_specs(draw, specs, x, y, max_width, 16, 25)

        draw.rounded_rectangle(
            (615, 493, 1135, 548),
            radius=10, fill="#1d2b20", outline="#397a45", width=2
        )
        draw.text(
            (632, 509), "WHATSAPP",
            font=_font(16, True), fill="#9ee6a9"
        )
        draw.text(
            (1118, 507), WHATSAPP,
            font=_font(22, True), fill=WHITE, anchor="ra"
        )

        draw.line((65, 575, width - 65, 575),
                  fill="#65501f", width=2)
        draw.text(
            (65, 590), "QUALITY PARTS - RELIABLE PERFORMANCE",
            font=_font(17, True), fill=WHITE
        )
        draw.text(
            (width - 65, 590), WEBSITE,
            font=_font(21, True), fill=GOLD, anchor="ra"
        )

    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()
