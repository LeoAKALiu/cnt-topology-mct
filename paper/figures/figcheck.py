"""Layout self-check shared by the data-figure scripts (make_figures.py, make_effect_figures.py, make_site_charts.py).

After the final layout is fixed and before saving, `assert_clean(fig, name)` draws the figure and asserts:
  1 no two visible text artists overlap (titles, axis labels, in-range tick labels, annotations, figure texts, legends);
  2 no text or legend owned by one axes runs into the frame of another visible axes;
  3 no figure-level text or legend runs into the frame of any visible axes;
  4 the drawn content is no wider than the figure's designed width.
Text inside its own axes (and an axes' own legend) is allowed to overlap that axes' frame.
"""
import math

from matplotlib.legend import Legend
from matplotlib.text import Text


def _shown(t):
    return t is not None and t.get_visible() and t.get_text().strip() != ''


def _rect(b):
    return [(b.x0, b.y0), (b.x1, b.y0), (b.x1, b.y1), (b.x0, b.y1)]


def _shape(artist, ren):
    """Outline polygon in display pixels: the true rotated rectangle for rotated text (its axis-aligned box would
    report false overlaps between neighbouring slanted tick labels), the bounding box otherwise."""
    ext = artist.get_window_extent(ren)
    rot = artist.get_rotation() if isinstance(artist, Text) else 0
    ang = rot % 180   # the outline only depends on the angle modulo 180
    if ang in (0, 90):
        return _rect(ext)
    artist.set_rotation(0)
    flat = artist.get_window_extent(ren)
    artist.set_rotation(rot)   # restore the original angle, not the folded one
    w, h, a = flat.width / 2, flat.height / 2, math.radians(ang)
    cx, cy = (ext.x0 + ext.x1) / 2, (ext.y0 + ext.y1) / 2   # a rotated rectangle is centred in its bounding box
    return [(cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a))
            for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]


def _sat_overlap(p, q, tol):
    """Separating-axis test for two convex quadrilaterals; True if they overlap by more than tol pixels."""
    for poly in (p, q):
        for i in range(4):
            (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % 4]
            nx, ny = y0 - y1, x1 - x0
            norm = math.hypot(nx, ny) or 1.0
            pa = [(x * nx + y * ny) / norm for x, y in p]
            pb = [(x * nx + y * ny) / norm for x, y in q]
            if min(pa) + tol >= max(pb) or min(pb) + tol >= max(pa):
                return False
    return True


def _in_view(axis, tick):
    lo, hi = sorted(axis.get_view_interval())
    span = hi - lo
    return lo - 1e-9 * max(span, 1) <= tick.get_loc() <= hi + 1e-9 * max(span, 1)


def _items(fig, ren):
    out = []   # (label, owner axes or None, outline polygon in display pixels)
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        for c in ax.get_children():
            if isinstance(c, Text) and _shown(c):
                out.append((f'text {c.get_text()[:40]!r}', ax, _shape(c, ren)))
            elif isinstance(c, Legend) and c.get_visible():
                out.append(('legend', ax, _shape(c, ren)))
        if not ax.axison:
            continue
        for axis in (ax.xaxis, ax.yaxis):
            if _shown(axis.label):
                out.append((f'axis label {axis.label.get_text()[:40]!r}', ax, _shape(axis.label, ren)))
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                if not _in_view(axis, tick):
                    continue
                for lab in (tick.label1, tick.label2):
                    if _shown(lab):
                        out.append((f'tick {lab.get_text()[:20]!r}', ax, _shape(lab, ren)))
    for t in fig.texts:
        if _shown(t):
            out.append((f'figure text {t.get_text()[:40]!r}', None, _shape(t, ren)))
    for lg in fig.legends:
        if lg.get_visible():
            out.append(('figure legend', None, _shape(lg, ren)))
    return out


def assert_clean(fig, name, tol=0.5, inside=()):
    """Raise AssertionError listing every text/legend collision of `fig`; return the number of checked artists.

    inside: (artist, axes) pairs whose artist must also stay within that axes' frame (e.g. a threshold label)."""
    fig.canvas.draw()
    ren = fig.canvas.get_renderer()
    items = _items(fig, ren)
    frames = [(ax, _rect(ax.get_window_extent(ren))) for ax in fig.axes if ax.get_visible() and ax.axison]
    bad = []
    for i, (la, oa, ba) in enumerate(items):
        for lb, ob, bb in items[i + 1:]:
            if _sat_overlap(ba, bb, tol):
                bad.append(f'{la} overlaps {lb}')
        for ax, fb in frames:
            if ax is oa or (oa is not None and (ax in oa.child_axes or oa in ax.child_axes)):
                continue
            if _sat_overlap(ba, fb, tol):
                bad.append(f'{la} runs into the frame of axes "{ax.get_title() or ax.get_label()}"')
    for artist, ax in inside:
        a, f = artist.get_window_extent(ren), ax.get_window_extent(ren)
        if a.x0 < f.x0 - tol or a.x1 > f.x1 + tol or a.y0 < f.y0 - tol or a.y1 > f.y1 + tol:
            bad.append(f'{artist} leaves its axes "{ax.get_title()}"')
    # 4 the content fits the designed width (190 mm double column, 90 mm single column): savefig(bbox_inches='tight')
    #   would otherwise widen the canvas and LaTeX would shrink every font to fit \textwidth
    tight_mm = fig.get_tightbbox(ren).width * 25.4
    design_mm = fig.get_figwidth() * 25.4
    if tight_mm > design_mm + 0.5:
        bad.append(f'content is {tight_mm:.1f} mm wide, more than the designed {design_mm:.1f} mm')
    assert not bad, f'{name}: ' + '; '.join(bad[:12]) + (f' (+{len(bad) - 12} more)' if len(bad) > 12 else '')
    return len(items)
