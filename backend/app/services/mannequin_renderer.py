"""Clay dress-form mannequin: one smooth 3D statue + user's face."""

from __future__ import annotations

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

CANVAS_W = 900
CANVAS_H = 1800


def _studio_background() -> Image.Image:
    grad = Image.new("RGB", (1, 2), (236, 237, 239))
    grad.putpixel((0, 1), (198, 202, 208))
    return grad.resize((CANVAS_W, CANVAS_H), Image.Resampling.BILINEAR).convert("RGBA")


def _lighting_map() -> Image.Image:
    """Soft key light from upper-left, like a studio clay render."""
    light = Image.new("L", (CANVAS_W, CANVAS_H), 0)
    draw = ImageDraw.Draw(light)
    draw.ellipse([-120, -80, 620, 980], fill=255)
    draw.ellipse([200, 200, 980, 1700], fill=170)
    light = light.filter(ImageFilter.GaussianBlur(radius=90))
    return light


def _oval(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float) -> None:
    draw.ellipse([int(cx - rx), int(cy - ry), int(cx + rx), int(cy + ry)], fill=255)


def _build_silhouette(
    *,
    shoulder_r: float,
    chest_r: float,
    waist_r: float,
    hip_r: float,
) -> Image.Image:
    mask = Image.new("L", (CANVAS_W, CANVAS_H), 0)
    d = ImageDraw.Draw(mask)
    cx = CANVAS_W / 2

    # Head + neck
    _oval(d, cx, 168, 62, 76)
    d.rectangle([int(cx - 20), 220, int(cx + 20), 275], fill=255)

    # Torso as a smooth closed shape
    torso = [
        (cx - 22, 238),
        (cx - shoulder_r, 275),
        (cx - chest_r, 370),
        (cx - waist_r, 530),
        (cx - hip_r, 640),
        (cx - hip_r * 0.42, 725),
        (cx + hip_r * 0.42, 725),
        (cx + hip_r, 640),
        (cx + waist_r, 530),
        (cx + chest_r, 370),
        (cx + shoulder_r, 275),
        (cx + 22, 238),
    ]
    d.polygon([(int(x), int(y)) for x, y in torso], fill=255)

    # Shoulder caps so arms attach to the torso
    _oval(d, cx - shoulder_r + 8, 290, 36, 28)
    _oval(d, cx + shoulder_r - 8, 290, 36, 28)
    arm_w = 28 + max(0.0, chest_r - 70) * 0.08
    for side in (-1.0, 1.0):
        sx = cx + side * (shoulder_r - 8)
        _oval(d, sx + side * 18, 390, arm_w, 118)
        _oval(d, sx + side * 58, 620, arm_w * 0.88, 128)
        _oval(d, sx + side * 86, 768, 24, 30)

    # Legs + feet
    thigh_w = hip_r * 0.34
    calf_w = thigh_w * 0.78
    for side in (-1.0, 1.0):
        hx = cx + side * hip_r * 0.34
        _oval(d, hx, 930, thigh_w, 230)
        _oval(d, hx, 1320, calf_w, 230)
        _oval(d, hx + side * 10, 1595, 32, 55)

    # Merge limbs into one clay body (no separate oval look)
    mask = mask.filter(ImageFilter.MaxFilter(9))
    mask = mask.filter(ImageFilter.GaussianBlur(radius=7))
    return mask


def _extract_face(cutout: Image.Image, *, selfie: bool = False) -> Image.Image | None:
    rgba = cutout.convert("RGBA")
    if selfie or rgba.getchannel("A").getextrema()[0] > 200:
        # Close-up face photo: oval the upper-center of the frame.
        w, h = rgba.size
        side = min(w, h)
        cx, cy = w / 2, h * 0.42
        box = (
            int(max(0, cx - side * 0.38)),
            int(max(0, cy - side * 0.42)),
            int(min(w, cx + side * 0.38)),
            int(min(h, cy + side * 0.48)),
        )
        face = rgba.crop(box)
        matte = Image.new("L", face.size, 0)
        ImageDraw.Draw(matte).ellipse([2, 2, face.width - 3, face.height - 3], fill=255)
        matte = matte.filter(ImageFilter.GaussianBlur(radius=3))
        if face.mode != "RGBA":
            face = face.convert("RGBA")
        face.putalpha(matte)
        return face

    alpha = rgba.getchannel("A")
    bbox = alpha.point(lambda p: 255 if p > 30 else 0).getbbox()
    if bbox is None:
        return _extract_face(rgba, selfie=True)
    x0, y0, x1, y1 = bbox
    body_h = max(1, y1 - y0)
    body_w = max(1, x1 - x0)
    # Tall full-body vs already-a-head crop
    if body_h / max(1, body_w) < 1.35:
        return _extract_face(rgba.crop(bbox), selfie=True)
    head_h = int(body_h * 0.17)
    head_w = int(body_w * 0.38)
    cx = (x0 + x1) / 2
    hx0 = int(max(0, cx - head_w / 2))
    hy0 = int(max(0, y0))
    hx1 = int(min(rgba.width, cx + head_w / 2))
    hy1 = int(min(rgba.height, y0 + head_h))
    if hx1 - hx0 < 24 or hy1 - hy0 < 24:
        return None
    face = rgba.crop((hx0, hy0, hx1, hy1))
    matte = Image.new("L", face.size, 0)
    ImageDraw.Draw(matte).ellipse([3, 3, face.width - 4, face.height - 4], fill=255)
    matte = matte.filter(ImageFilter.GaussianBlur(radius=3))
    face.putalpha(ImageChops.multiply(face.getchannel("A"), matte))
    return face


def render_clay_mannequin(
    front_cutout: Image.Image,
    *,
    height_cm: float,
    shoulder_cm: float,
    chest_cm: float,
    waist_cm: float,
    hip_cm: float,
    gender: str | None,
    face_selfie: bool = False,
) -> Image.Image:
    """A-pose clay statue scaled to the user, with photographed face on the head."""
    women = "women" in (gender or "").lower() or (gender or "").lower() in {"f", "female"}
    height = max(150.0, float(height_cm))
    px = 1520.0 / height

    shoulder_r = max(72.0, min(118.0, float(shoulder_cm) * 0.42 * px))
    chest_r = max(58.0, min(108.0, (float(chest_cm) / 2.35) * 0.50 * px))
    waist_r = max(46.0, min(92.0, (float(waist_cm) / 2.3) * 0.50 * px))
    hip_r = max(54.0, min(110.0, (float(hip_cm) / 2.25) * 0.50 * px))
    if women:
        hip_r = max(hip_r, waist_r * 1.16)
        shoulder_r *= 0.95
    else:
        chest_r = max(chest_r, waist_r * 1.08)

    silhouette = _build_silhouette(
        shoulder_r=shoulder_r,
        chest_r=chest_r,
        waist_r=waist_r,
        hip_r=hip_r,
    )

    clay = Image.new("RGB", (CANVAS_W, CANVAS_H), (208, 210, 214))
    light = _lighting_map()
    shaded = ImageChops.multiply(clay, ImageOps.colorize(light, (150, 154, 160), (245, 246, 248)))
    statue = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    statue.paste(shaded.convert("RGBA"), mask=silhouette)

    # Subtle muscle / volume marks (very soft)
    volume = Image.new("L", (CANVAS_W, CANVAS_H), 0)
    vd = ImageDraw.Draw(volume)
    cx = CANVAS_W / 2
    vd.ellipse([int(cx - chest_r * 0.7), 330, int(cx - 8), 430], fill=40)
    vd.ellipse([int(cx + 8), 330, int(cx + chest_r * 0.7), 430], fill=40)
    vd.ellipse([int(cx - 18), 500, int(cx + 18), 700], fill=28)
    volume = volume.filter(ImageFilter.GaussianBlur(radius=12))
    dark = Image.new("RGBA", (CANVAS_W, CANVAS_H), (140, 144, 150, 0))
    dark.putalpha(ImageChops.multiply(volume, silhouette.point(lambda p: min(255, p))))
    statue = Image.alpha_composite(statue, dark)

    canvas = Image.alpha_composite(_studio_background(), statue)

    face = _extract_face(front_cutout, selfie=face_selfie)
    if face is not None:
        tw, th = 128, 156
        face = face.resize((tw, th), Image.Resampling.LANCZOS)
        face = ImageEnhance.Color(face).enhance(0.88)
        face = ImageEnhance.Contrast(face).enhance(1.05)
        canvas.paste(face, (int(cx - tw / 2), 92), face)

    shadow = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([int(cx - 140), 1694, int(cx + 140), 1742], fill=(90, 94, 98, 55))
    canvas = Image.alpha_composite(canvas, shadow.filter(ImageFilter.GaussianBlur(radius=12)))
    return canvas.convert("RGB")
