"""Dependency-light SVG and HTML reports for numerical evidence examples."""

from html import escape
from pathlib import Path

COLORS = {"trust": "#2f6fbd", "uncertainty": "#239656", "conflict": "#e78025"}


def _text(x, y, value, size=14, color="#263649", weight="400"):
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{color}" '
            f'font-weight="{weight}">{escape(str(value))}</text>')


def render_svg(records, scores):
    if len(records) != len(scores) or not records:
        raise ValueError("Report records and scores must have the same nonzero length.")
    width, columns, gap, margin = 1240, 3, 22, 30
    card_width, card_height = (width - 2 * margin - 2 * gap) / columns, 342
    rows = (len(records) + columns - 1) // columns
    height = 164 + rows * (card_height + gap) + 64
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<title>NCTM core demonstration</title>',
        '<desc>Computed Trust, Uncertainty, Conflict, effective evidence supports, and constraint factors for each numerical example.</desc>',
        '<rect width="100%" height="100%" fill="#f4f7fa"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
        _text(30, 48, "NCTM · Trust measurement core", 30, weight="700"),
        _text(30, 80, "Pre-extracted evidence → Reference calibration → Dependence-aware fusion → Trust state", 17),
        _text(30, 112, "Actual cached observations · Current frozen scoring rule · Continuous diagnostics", 15, "#5b6b7e"),
    ]
    for i, (record, score) in enumerate(zip(records, scores)):
        x = margin + (i % columns) * (card_width + gap)
        y = 144 + (i // columns) * (card_height + gap)
        parts.extend([
            f'<g transform="translate({x:g},{y:g})">',
            f'<rect width="{card_width:g}" height="{card_height}" rx="14" fill="white" stroke="#d2dce6"/>',
            _text(20, 31, record.get("label") or record.get("case_id", f"Observation {i + 1}"), 20, weight="700"),
            _text(20, 54, record.get("dataset") or "Image evidence", 13, "#65758a"),
        ])
        for offset, field in zip((20, 153, 264), ("trust", "uncertainty", "conflict")):
            parts.append(_text(offset, 84, field.capitalize(), 14, COLORS[field]))
            parts.append(_text(offset, 120, f"{score[field]:.3f}", 31, COLORS[field], "700"))
        parts.extend([
            f'<path d="M20 140 H{card_width - 20:g}" stroke="#e4eaf0"/>',
            _text(20, 164, "Effective normality supports", 13, "#65758a"),
        ])
        for row, (label, field, color) in enumerate((
            ("Distribution", "support_distribution", "#547eae"),
            ("Quality", "support_quality", "#40a087"),
            ("Structure", "support_structure", "#e69543"),
        )):
            yy, value = 187 + row * 35, score[field]
            bar_width = card_width - 174
            parts.extend([
                _text(20, yy + 3, label, 14),
                f'<rect x="119" y="{yy - 10}" width="{bar_width:g}" height="14" rx="3" fill="#edf1f5"/>',
                f'<rect x="119" y="{yy - 10}" width="{bar_width * value:g}" height="14" rx="3" fill="{color}"/>',
                _text(card_width - 45, yy + 3, f"{value:.2f}", 13),
            ])
        parts.extend([
            f'<path d="M20 280 H{card_width - 20:g}" stroke="#e4eaf0"/>',
            _text(20, 304, f'Paired factor  {score["factor_paired"]:.3f}', 14),
            _text(20, 328, f'Trust before pairing  {score["trust_before_pair"]:.3f}', 13, "#65758a"),
            _text(224, 304, f'Bound  {score["trust_upper_bound"]:.3f}', 14),
            '</g>',
        ])
    footer = height - 51
    parts.extend([
        _text(30, footer, "Trust, Uncertainty, and Conflict are separate measurements. Their values need not sum to one.", 15),
        _text(30, footer + 25, "Paired factor: multiplicative constraint from the quality–structure relationship. Bound: product of the final anomaly factors.", 14, "#65758a"),
        '</g></svg>',
    ])
    return "\n".join(parts) + "\n"


def write_reports(directory, records, scores):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    svg = render_svg(records, scores)
    (directory / "report.svg").write_text(svg, encoding="utf-8")
    fields = ("case_id", "trust", "uncertainty", "conflict", "factor_paired", "trust_upper_bound")
    header = "".join(f"<th>{escape(field)}</th>" for field in fields)
    table = []
    for i, (record, score) in enumerate(zip(records, scores)):
        values = [record.get("case_id") or f"row_{i + 1}"] + [f"{score[field]:.6f}" for field in fields[1:]]
        table.append("<tr>" + "".join(f"<td>{escape(value)}</td>" for value in values) + "</tr>")
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>NCTM core demonstration</title>
<style>body{{margin:0;background:#f4f7fa;color:#263649;font:15px Arial,sans-serif}}
main{{max-width:1240px;margin:auto;padding:16px}}svg{{display:block;width:100%;height:auto}}
.table{{overflow:auto;margin:12px 14px 30px}}table{{border-collapse:collapse;width:100%;background:white}}
th,td{{padding:12px 16px;border-bottom:1px solid #dce4ec;text-align:left;white-space:nowrap}}
th{{font-size:13px;color:#526477}}h2,p{{margin:18px 14px}}</style></head>
<body><main>{svg}<h2>Computed values</h2><p>Full numerical results and intermediate factors are in scores.csv.</p>
<div class="table"><table><thead><tr>{header}</tr></thead><tbody>{''.join(table)}</tbody></table></div>
</main></body></html>\n"""
    (directory / "report.html").write_text(html, encoding="utf-8")
