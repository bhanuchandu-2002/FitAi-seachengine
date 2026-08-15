"""Body scan: multi-angle photos → HD cutout avatar + measurements (fast path)."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_profile import UserProfile
from app.services.mannequin_renderer import render_clay_mannequin
from app.data.body_presets import measurements_for_preset
from app.services.profile_service import ProfileNotFoundError, get_profile

UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads" / "body-scans"
MAX_IMAGE_BYTES = 12 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}

# Working sizes — large phone photos were the main slowdown (MaxFilter on 12MP).
MEASURE_MAX_EDGE = 720
CUTOUT_MAX_EDGE = 1600
MASK_WORK_EDGE = 560
STATUE_HEIGHT = 1800
JPEG_QUALITY = 90

PHOTO_SLOTS = ("front", "back", "left", "right", "side")


@dataclass
class BodyMeasurements:
    height_cm: float
    shoulder_cm: float
    chest_cm: float
    waist_cm: float
    hip_cm: float
    preferred_size: str
    confidence: float


@dataclass
class BodyScanResult:
    measurements: BodyMeasurements
    front_photo_url: str
    back_photo_url: str
    statue_url: str
    notes: list[str]
    left_photo_url: str | None = None
    right_photo_url: str | None = None
    side_photo_url: str | None = None
    photo_urls: dict[str, str] = field(default_factory=dict)


class BodyScanError(Exception):
    pass


def _ensure_user_dir(user_id: UUID) -> Path:
    path = UPLOAD_ROOT / str(user_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _load_image(data: bytes, label: str) -> Image.Image:
    if not data:
        raise BodyScanError(f"{label} photo is empty.")
    if len(data) > MAX_IMAGE_BYTES:
        raise BodyScanError(f"{label} photo must be under 12MB.")
    try:
        image = Image.open(io.BytesIO(data))
        image = ImageOps.exif_transpose(image)
        return image.convert("RGBA")
    except Exception as exc:  # noqa: BLE001
        raise BodyScanError(f"{label} photo could not be read.") from exc


def _fit_max_edge(image: Image.Image, max_edge: int) -> Image.Image:
    w, h = image.size
    edge = max(w, h)
    if edge <= max_edge:
        return image
    scale = max_edge / edge
    return image.resize(
        (max(1, int(w * scale)), max(1, int(h * scale))),
        Image.Resampling.BILINEAR,
    )


def _flood_background_mask(rgb: Image.Image, thresh: int = 36) -> Image.Image:
    """Flood from every edge so wall AND floor drop out (not only the top corner)."""
    marked = rgb.convert("RGB").copy()
    w, h = marked.size
    px = marked.load()
    assert px is not None
    seeds = [
        (2, 2),
        (w - 3, 2),
        (2, h - 3),
        (w - 3, h - 3),
        (w // 2, 2),
        (w // 2, h - 3),
        (2, h // 2),
        (w - 3, h // 2),
        (w // 4, 2),
        (3 * w // 4, 2),
        (w // 4, h - 3),
        (3 * w // 4, h - 3),
    ]
    for seed in seeds:
        if px[seed[0], seed[1]] != (255, 0, 255):
            ImageDraw.floodfill(marked, seed, (255, 0, 255), thresh=thresh)
    r, g, b = marked.split()
    mag = ImageChops.multiply(
        ImageChops.multiply(
            r.point(lambda p: 255 if p > 250 else 0),
            g.point(lambda p: 255 if p < 8 else 0),
        ),
        b.point(lambda p: 255 if p > 250 else 0),
    )
    return mag.point(lambda p: 0 if p > 128 else 255)


def _keep_largest_blob(mask: Image.Image) -> Image.Image:
    """Keep the largest opaque region so leftover furniture is dropped."""
    sw = max(48, mask.width // 4)
    sh = max(48, mask.height // 4)
    small = mask.resize((sw, sh), Image.Resampling.NEAREST).point(lambda p: 255 if p > 128 else 0)
    w, h = small.size
    pixels = small.load()
    assert pixels is not None
    visited = bytearray(w * h)
    best: list[tuple[int, int]] = []

    def idx(x: int, y: int) -> int:
        return y * w + x

    for y in range(h):
        for x in range(w):
            i = idx(x, y)
            if visited[i] or pixels[x, y] < 128:
                continue
            stack = [(x, y)]
            visited[i] = 1
            blob: list[tuple[int, int]] = []
            while stack:
                cx, cy = stack.pop()
                blob.append((cx, cy))
                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if 0 <= nx < w and 0 <= ny < h:
                        ni = idx(nx, ny)
                        if not visited[ni] and pixels[nx, ny] >= 128:
                            visited[ni] = 1
                            stack.append((nx, ny))
            if len(blob) > len(best):
                best = blob

    cleaned = Image.new("L", (w, h), 0)
    if best:
        ImageDraw.Draw(cleaned).point(best, fill=255)
    full = cleaned.resize(mask.size, Image.Resampling.BILINEAR)
    # Intersect with original so we don't reintroduce blockiness as the only mask.
    return ImageChops.multiply(mask, full.point(lambda p: 255 if p > 80 else 0))


def _smooth_mask(mask: Image.Image, full_size: tuple[int, int]) -> Image.Image:
    """Upscale with LANCZOS so edges stay smooth — never blocky nearest-neighbor."""
    closed = mask.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    closed = closed.filter(ImageFilter.GaussianBlur(radius=1.6))
    closed = closed.point(lambda p: 255 if p > 90 else 0)
    smooth = closed.resize(full_size, Image.Resampling.LANCZOS)
    smooth = smooth.filter(ImageFilter.GaussianBlur(radius=1.2))
    return smooth.point(lambda p: 255 if p > 96 else (int(p * 1.4) if p > 40 else 0))


def _remove_background(image: Image.Image) -> Image.Image:
    """Auto cutout for indoor photos: flood from borders, keep largest person blob."""
    rgba = image.convert("RGBA")
    w, h = rgba.size
    work = _fit_max_edge(rgba, MASK_WORK_EDGE).convert("RGB")
    person = _flood_background_mask(work, thresh=24)
    person = _keep_largest_blob(person)
    alpha = _smooth_mask(person, (w, h))

    # If the mask ate almost everything (white shirt vs wall), fall back to center band.
    bbox = alpha.point(lambda p: 255 if p > 40 else 0).getbbox()
    coverage = 0.0
    if bbox:
        coverage = ((bbox[2] - bbox[0]) * (bbox[3] - bbox[1])) / max(1, w * h)
    if coverage < 0.08 or coverage > 0.92:
        alpha = _center_person_fallback(rgba)

    out = rgba.copy()
    out.putalpha(alpha)
    return _crop_to_person(out)


def _center_person_fallback(image: Image.Image) -> Image.Image:
    """Last-resort oval around the standing figure when flood-fill fails."""
    w, h = image.size
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse(
        [int(w * 0.28), int(h * 0.04), int(w * 0.72), int(h * 0.98)],
        fill=255,
    )
    return mask.filter(ImageFilter.GaussianBlur(radius=8))


def _crop_to_person(cutout: Image.Image, pad_ratio: float = 0.08) -> Image.Image:
    alpha = cutout.getchannel("A")
    binary = alpha.point(lambda p: 255 if p > 24 else 0)
    w, h = binary.size
    # Ignore near-full-width rows (leftover floor/rug) when computing the body box.
    rows: list[tuple[int, int, int]] = []
    for y in range(h):
        row = list(binary.crop((0, y, w, y + 1)).getdata())
        lit = [i for i, p in enumerate(row) if p > 80]
        if len(lit) < 8:
            continue
        span = lit[-1] - lit[0] + 1
        if span > w * 0.72:
            continue
        rows.append((y, lit[0], lit[-1]))
    if not rows:
        bbox = binary.getbbox()
        if bbox is None:
            return cutout
        x0, y0, x1, y1 = bbox
    else:
        y0 = rows[0][0]
        y1 = rows[-1][0] + 1
        x0 = min(r[1] for r in rows)
        x1 = max(r[2] for r in rows) + 1
    pad_x = int((x1 - x0) * pad_ratio)
    pad_y = int((y1 - y0) * pad_ratio)
    x0 = max(0, x0 - pad_x)
    y0 = max(0, y0 - pad_y)
    x1 = min(cutout.width, x1 + pad_x)
    y1 = min(cutout.height, y1 + pad_y)
    return cutout.crop((x0, y0, x1, y1))


def _body_bbox(mask: Image.Image) -> tuple[int, int, int, int]:
    bbox = mask.getbbox()
    if bbox is None:
        w, h = mask.size
        return int(w * 0.28), int(h * 0.05), int(w * 0.72), int(h * 0.98)
    return bbox


def _torso_width_px(mask: Image.Image, y: int, x0: int, x1: int) -> int:
    """Longest consecutive opaque run — ignores leftover furniture on the sides."""
    y = max(0, min(mask.height - 1, y))
    row = list(mask.crop((x0, y, x1, y + 1)).getdata())
    best = 0
    run = 0
    for p in row:
        if p > 80:
            run += 1
            if run > best:
                best = run
        else:
            run = 0
    if best < 4:
        return max(8, (x1 - x0) // 4)
    return best


def _anthropometric_priors(height_cm: float, gender: str | None) -> tuple[float, float, float, float]:
    """Typical adult proportions from height — used to stop XXL blow-ups from a messy mask."""
    gender_key = (gender or "").lower()
    women = "women" in gender_key or gender_key in {"f", "female"}
    if women:
        return (
            round(height_cm * 0.225, 1),  # shoulder
            round(height_cm * 0.52, 1),  # chest
            round(height_cm * 0.40, 1),  # waist
            round(height_cm * 0.56, 1),  # hip
        )
    return (
        round(height_cm * 0.247, 1),
        round(height_cm * 0.545, 1),
        round(height_cm * 0.445, 1),
        round(height_cm * 0.53, 1),
    )


def _blend_toward_prior(photo_cm: float, prior_cm: float, lo: float, hi: float) -> float:
    """If the photo reading is wildly off, trust height-based size (e.g. M not XXL)."""
    clamped = max(lo, min(hi, photo_cm))
    if abs(clamped - prior_cm) > prior_cm * 0.18:
        return round(prior_cm * 0.72 + clamped * 0.28, 1)
    return round(prior_cm * 0.35 + clamped * 0.65, 1)


def _estimate_from_cutout(
    cutout: Image.Image,
    *,
    height_cm: float,
    gender: str | None,
) -> BodyMeasurements:
    work = _fit_max_edge(cutout, MEASURE_MAX_EDGE)
    alpha = work.getchannel("A") if work.mode == "RGBA" else Image.new("L", work.size, 255)
    mask = alpha.point(lambda p: 255 if p > 40 else 0)
    x0, y0, x1, y1 = _body_bbox(mask)
    body_h = max(1, y1 - y0)
    scale = height_cm / body_h

    shoulder_y = y0 + int(body_h * 0.20)
    chest_y = y0 + int(body_h * 0.32)
    waist_y = y0 + int(body_h * 0.50)
    hip_y = y0 + int(body_h * 0.60)

    shoulder_w = _torso_width_px(mask, shoulder_y, x0, x1) * scale
    chest_w = _torso_width_px(mask, chest_y, x0, x1) * scale
    waist_w = _torso_width_px(mask, waist_y, x0, x1) * scale
    hip_w = _torso_width_px(mask, hip_y, x0, x1) * scale

    # Frontal width → girth. 2.05–2.15 is typical; 2.35 was inflating everyone to XL/XXL.
    photo_shoulder = shoulder_w * 0.98
    photo_chest = chest_w * 2.08
    photo_waist = waist_w * 2.02
    photo_hip = hip_w * 2.08

    p_sh, p_ch, p_wa, p_hi = _anthropometric_priors(height_cm, gender)
    shoulder_cm = _blend_toward_prior(photo_shoulder, p_sh, 36.0, 52.0)
    chest_cm = _blend_toward_prior(photo_chest, p_ch, 78.0, 118.0)
    waist_cm = _blend_toward_prior(photo_waist, p_wa, 62.0, 110.0)
    hip_cm = _blend_toward_prior(photo_hip, p_hi, 78.0, 120.0)

    gender_key = (gender or "").lower()
    if "women" in gender_key or gender_key in {"f", "female"}:
        preferred = _size_from_chest_women(chest_cm)
    else:
        preferred = _size_from_chest_men(chest_cm)

    coverage = body_h / max(1, work.height)
    confidence = round(min(92.0, 60.0 + coverage * 28.0), 1)

    return BodyMeasurements(
        height_cm=round(height_cm, 1),
        shoulder_cm=shoulder_cm,
        chest_cm=chest_cm,
        waist_cm=waist_cm,
        hip_cm=hip_cm,
        preferred_size=preferred,
        confidence=confidence,
    )


def _size_from_chest_men(chest_cm: float) -> str:
    # Indian / APAC ready-made: 38" ≈ M, 40" ≈ L
    if chest_cm < 90:
        return "S"
    if chest_cm < 98:
        return "M"
    if chest_cm < 106:
        return "L"
    if chest_cm < 114:
        return "XL"
    return "XXL"


def _size_from_chest_women(chest_cm: float) -> str:
    if chest_cm < 84:
        return "S"
    if chest_cm < 90:
        return "M"
    if chest_cm < 96:
        return "L"
    if chest_cm < 102:
        return "XL"
    return "XXL"


def _merge_measurements(
    estimates: dict[str, BodyMeasurements],
    gender: str | None,
    preferred_size: str | None = None,
) -> BodyMeasurements:
    weights = {
        "front": 1.0,
        "back": 0.7,
        "left": 0.45,
        "right": 0.45,
        "side": 0.4,
    }
    parts = [(m, weights.get(slot, 0.4)) for slot, m in estimates.items()]
    total_w = sum(w for _, w in parts) or 1.0
    height = next(iter(estimates.values())).height_cm
    shoulder = sum(m.shoulder_cm * w for m, w in parts) / total_w
    chest = sum(m.chest_cm * w for m, w in parts) / total_w
    waist = sum(m.waist_cm * w for m, w in parts) / total_w
    hip = sum(m.hip_cm * w for m, w in parts) / total_w
    conf = sum(m.confidence * w for m, w in parts) / total_w
    conf = min(94.0, conf + min(6.0, (len(parts) - 1) * 2.0))

    gender_key = (gender or "").lower()
    women = "women" in gender_key or gender_key in {"f", "female"}
    if women:
        preferred = _size_from_chest_women(chest)
    else:
        preferred = _size_from_chest_men(chest)

    saved = (preferred_size or "").strip().upper()
    if saved in {"XS", "S", "M", "L", "XL", "XXL"}:
        order = ["XS", "S", "M", "L", "XL", "XXL"]
        photo_i = order.index(preferred) if preferred in order else 2
        saved_i = order.index(saved)
        # Photo said XXL while profile/user is M → don't jump more than one size.
        if abs(photo_i - saved_i) > 1:
            preferred = saved
            conf = min(conf, 78.0)
        elif photo_i != saved_i:
            preferred = saved if abs(photo_i - saved_i) == 1 and saved_i < photo_i else preferred

    if "left" in estimates or "right" in estimates or "side" in estimates:
        side_vals = [estimates[k] for k in ("left", "right", "side") if k in estimates]
        if side_vals:
            side_waist = sum(m.waist_cm for m in side_vals) / len(side_vals)
            side_hip = sum(m.hip_cm for m in side_vals) / len(side_vals)
            waist = waist * 0.7 + side_waist * 0.3
            hip = hip * 0.7 + side_hip * 0.3

    return BodyMeasurements(
        height_cm=round(height, 1),
        shoulder_cm=round(shoulder, 1),
        chest_cm=round(chest, 1),
        waist_cm=round(waist, 1),
        hip_cm=round(hip, 1),
        preferred_size=preferred,
        confidence=round(conf, 1),
    )


def _build_hd_avatar(cutout: Image.Image) -> Image.Image:
    """HD cutout: keep your face/body shape, paint clothes white, no blocky overlay."""
    base = cutout.convert("RGBA")
    target_h = STATUE_HEIGHT
    scale = target_h / max(1, base.height)
    target_w = max(520, int(base.width * scale))
    if target_w > 1100:
        target_w = 1100
        target_h = max(1400, int(base.height * (1100 / max(1, base.width))))
    base = base.resize((target_w, target_h), Image.Resampling.LANCZOS)
    w, h = base.size

    alpha = base.getchannel("A")
    person = alpha.point(lambda p: 255 if p > 18 else 0)
    x0, y0, x1, y1 = _body_bbox(person)
    body_h = max(1, y1 - y0)
    head_cut = y0 + int(body_h * 0.16)

    # Recolor body pixels to a smooth white suit — follows the real silhouette.
    gray = base.convert("L")
    suit_rgb = Image.merge(
        "RGB",
        (
            gray.point(lambda p: min(255, 210 + int(p * 0.18))),
            gray.point(lambda p: min(255, 212 + int(p * 0.16))),
            gray.point(lambda p: min(255, 218 + int(p * 0.14))),
        ),
    )
    suit = suit_rgb.convert("RGBA")
    suit.putalpha(alpha)

    head_mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(head_mask).rectangle([0, 0, w, head_cut], fill=255)
    cx = (x0 + x1) / 2
    head_r = max(24, int((x1 - x0) * 0.28))
    ImageDraw.Draw(head_mask).ellipse(
        [cx - head_r, max(0, y0 - 8), cx + head_r, head_cut + 18],
        fill=255,
    )
    head_mask = head_mask.filter(ImageFilter.GaussianBlur(radius=3))
    head_mask = Image.composite(head_mask, Image.new("L", (w, h), 0), person)

    result = Image.composite(base, suit, head_mask)
    result.putalpha(alpha)
    return result


def _public_url(user_id: UUID, filename: str) -> str:
    return f"/uploads/body-scans/{user_id}/{filename}"


def _save_rgb_jpeg(image: Image.Image, path: Path) -> None:
    image.convert("RGB").save(path, "JPEG", quality=JPEG_QUALITY, optimize=True)


def process_preset_avatar(
    db: Session,
    user: User,
    *,
    face_bytes: bytes,
    height_cm: float | None,
    shape_id: str,
    shoulder_id: str,
    preferred_size: str | None,
    content_type: str | None,
) -> BodyScanResult:
    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise BodyScanError("Face photo must be JPEG, PNG, or WebP.")
    if not face_bytes:
        raise BodyScanError("Face photo is empty.")

    try:
        profile = get_profile(db, user)
    except ProfileNotFoundError as exc:
        raise BodyScanError("Create your profile before generating an avatar.") from exc

    resolved_height = float(height_cm or profile.height_cm or 0)
    if resolved_height < 120 or resolved_height > 230:
        raise BodyScanError("Provide a valid height (120–230 cm).")

    try:
        preset = measurements_for_preset(
            height_cm=resolved_height,
            gender=profile.gender,
            shape_id=shape_id,
            shoulder_id=shoulder_id or "regular",
        )
    except ValueError as exc:
        raise BodyScanError(str(exc)) from exc

    size = (preferred_size or preset["preferred_size"]).strip().upper()
    measurements = BodyMeasurements(
        height_cm=preset["height_cm"],
        shoulder_cm=preset["shoulder_cm"],
        chest_cm=preset["chest_cm"],
        waist_cm=preset["waist_cm"],
        hip_cm=preset["hip_cm"],
        preferred_size=size,
        confidence=88.0,
    )

    face_image = _load_image(face_bytes, "Face")
    statue = render_clay_mannequin(
        face_image,
        height_cm=measurements.height_cm,
        shoulder_cm=measurements.shoulder_cm,
        chest_cm=measurements.chest_cm,
        waist_cm=measurements.waist_cm,
        hip_cm=measurements.hip_cm,
        gender=profile.gender,
        face_selfie=True,
    )

    user_dir = _ensure_user_dir(user.id)
    face_name = "face.jpg"
    _save_rgb_jpeg(face_image, user_dir / face_name)
    statue_name = "statue.png"
    statue.save(user_dir / statue_name, "PNG", optimize=True)

    face_url = _public_url(user.id, face_name)
    statue_url = _public_url(user.id, statue_name)

    profile.height_cm = measurements.height_cm
    profile.shoulder_cm = measurements.shoulder_cm
    profile.chest_cm = measurements.chest_cm
    profile.waist_cm = measurements.waist_cm
    profile.hip_cm = measurements.hip_cm
    profile.preferred_size = measurements.preferred_size
    profile.body_type = preset["shape_id"]
    profile.body_front_photo_url = face_url
    profile.body_statue_url = statue_url
    profile.body_scan_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(profile)

    notes = [
        f"Body: {preset['shape_label']} · {preset['shoulder_label']} · {measurements.height_cm:.0f} cm.",
        "Shoulder width is independent of height — broad shoulders on a shorter frame are supported.",
        "Your face photo is placed on the clay 3D mannequin. No full-body photo required.",
        f"Ready-made size from this shape: {measurements.preferred_size}.",
    ]

    return BodyScanResult(
        measurements=measurements,
        front_photo_url=face_url,
        back_photo_url=face_url,
        statue_url=statue_url,
        notes=notes,
        photo_urls={"face": face_url},
    )


def process_body_scan(
    db: Session,
    user: User,
    *,
    photos: dict[str, bytes],
    height_cm: float | None,
    content_types: dict[str, str | None],
    preferred_size: str | None = None,
) -> BodyScanResult:
    if "front" not in photos or "back" not in photos:
        raise BodyScanError("Front and back photos are required.")

    for slot, data in photos.items():
        ctype = (content_types.get(slot) or "").lower()
        if ctype and ctype not in ALLOWED_CONTENT_TYPES:
            raise BodyScanError(f"{slot.title()} photo must be JPEG, PNG, or WebP.")
        if not data:
            raise BodyScanError(f"{slot.title()} photo is empty.")

    try:
        profile = get_profile(db, user)
    except ProfileNotFoundError as exc:
        raise BodyScanError("Create your profile with height before body scan.") from exc

    resolved_height = float(height_cm or profile.height_cm or 0)
    if resolved_height < 120 or resolved_height > 230:
        raise BodyScanError("Provide a valid height (120–230 cm) for accurate scaling.")

    # Load + downscale early (this is why generation felt slow before)
    loaded: dict[str, Image.Image] = {}
    for slot, data in photos.items():
        img = _load_image(data, slot.title())
        loaded[slot] = _fit_max_edge(img, CUTOUT_MAX_EDGE)

    # Cut out backgrounds (front drives avatar; others for measure)
    cutouts: dict[str, Image.Image] = {}
    for slot, img in loaded.items():
        cutouts[slot] = _remove_background(img)

    estimates: dict[str, BodyMeasurements] = {}
    for slot, cut in cutouts.items():
        estimates[slot] = _estimate_from_cutout(
            cut, height_cm=resolved_height, gender=profile.gender
        )

    if preferred_size:
        profile.preferred_size = preferred_size.strip().upper()[:8]

    measurements = _merge_measurements(
        estimates,
        profile.gender,
        preferred_size=profile.preferred_size,
    )

    statue = render_clay_mannequin(
        cutouts["front"],
        height_cm=measurements.height_cm,
        shoulder_cm=measurements.shoulder_cm,
        chest_cm=measurements.chest_cm,
        waist_cm=measurements.waist_cm,
        hip_cm=measurements.hip_cm,
        gender=profile.gender,
    )

    user_dir = _ensure_user_dir(user.id)
    photo_urls: dict[str, str] = {}

    for slot, img in loaded.items():
        name = f"{slot}.jpg"
        # Save cutout preview for front/back as cleaned RGB on neutral
        cut = cutouts[slot]
        preview = Image.new("RGB", cut.size, (248, 248, 250))
        preview.paste(cut, mask=cut.getchannel("A") if cut.mode == "RGBA" else None)
        _save_rgb_jpeg(preview, user_dir / name)
        photo_urls[slot] = _public_url(user.id, name)

    statue_name = "statue.png"
    statue.save(user_dir / statue_name, "PNG", optimize=True)
    statue_url = _public_url(user.id, statue_name)

    front_url = photo_urls["front"]
    back_url = photo_urls["back"]

    profile.height_cm = measurements.height_cm
    profile.shoulder_cm = measurements.shoulder_cm
    profile.chest_cm = measurements.chest_cm
    profile.waist_cm = measurements.waist_cm
    profile.hip_cm = measurements.hip_cm
    profile.preferred_size = measurements.preferred_size
    profile.body_front_photo_url = front_url
    profile.body_back_photo_url = back_url
    profile.body_statue_url = statue_url
    profile.body_scan_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(profile)

    angle_note = ", ".join(sorted(photo_urls.keys()))
    notes = [
        f"Processed angles: {angle_note}.",
        "Clay mannequin built in A-pose (white statue style) using your shoulder, chest, waist, hip, and height.",
        "Your face is taken from the front photo and placed on the mannequin head.",
        "Clothes from the photo are not kept — the body is a smooth dress-form for virtual try-on.",
    ]

    return BodyScanResult(
        measurements=measurements,
        front_photo_url=front_url,
        back_photo_url=back_url,
        statue_url=statue_url,
        notes=notes,
        left_photo_url=photo_urls.get("left"),
        right_photo_url=photo_urls.get("right"),
        side_photo_url=photo_urls.get("side"),
        photo_urls=photo_urls,
    )


def get_body_scan_summary(profile: UserProfile) -> dict | None:
    if not profile.body_statue_url and profile.shoulder_cm is None:
        return None

    user_dir = UPLOAD_ROOT / str(profile.user_id)
    extras: dict[str, str | None] = {}
    for slot in ("left", "right", "side"):
        path = user_dir / f"{slot}.jpg"
        extras[f"{slot}_photo_url"] = (
            _public_url(profile.user_id, f"{slot}.jpg") if path.exists() else None
        )

    return {
        "height_cm": float(profile.height_cm) if profile.height_cm is not None else None,
        "shoulder_cm": float(profile.shoulder_cm) if profile.shoulder_cm is not None else None,
        "chest_cm": float(profile.chest_cm) if profile.chest_cm is not None else None,
        "waist_cm": float(profile.waist_cm) if profile.waist_cm is not None else None,
        "hip_cm": float(profile.hip_cm) if profile.hip_cm is not None else None,
        "preferred_size": profile.preferred_size,
        "front_photo_url": profile.body_front_photo_url,
        "back_photo_url": profile.body_back_photo_url,
        "statue_url": profile.body_statue_url,
        "scanned_at": profile.body_scan_at,
        **extras,
    }
