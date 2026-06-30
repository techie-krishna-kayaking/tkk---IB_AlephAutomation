from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from collections import defaultdict

from .comparator import ComparisonRow


def _fmt_value(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:,.2f}"


def generate_html_report(
    rows: list[ComparisonRow],
    scenario: str,
    output_path: str | Path,
) -> Path:
    """Generate shareable side-by-side HTML report with mismatch highlighting."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    mismatch_count = sum(1 for row in rows if row.status != "match")
    match_count = len(rows) - mismatch_count

    tr_html = []
    for row in rows:
        row_class = "mismatch" if row.status != "match" else "match"
        tr_html.append(
            """
            <tr class=\"{row_class}\">
              <td>{metric}</td>
              <td>{period}</td>
              <td>{filters}</td>
              <td class=\"num\">{tableau}</td>
              <td class=\"num\">{excel}</td>
              <td>{status}</td>
              <td>{reason}</td>
            </tr>
            """.format(
                row_class=row_class,
                metric=row.metric_name,
                period=row.period,
                filters=row.filter_key,
                tableau=_fmt_value(row.tableau_value),
                excel=_fmt_value(row.excel_value),
                status=row.status,
                reason=row.reason,
            ).strip()
        )

    periods = sorted({row.period for row in rows})
    metric_map: dict[str, dict[str, ComparisonRow]] = defaultdict(dict)
    for row in rows:
        metric_map[row.metric_name][row.period] = row

    matrix_rows_html = []
    for metric in sorted(metric_map.keys()):
        per_period = metric_map[metric]

        tableau_cells = []
        excel_cells = []
        delta_cells = []

        for period in periods:
            row = per_period.get(period)
            if not row:
                tableau_cells.append('<td class="num">-</td>')
                excel_cells.append('<td class="num">-</td>')
                delta_cells.append('<td class="num">-</td>')
                continue

            mismatch_cls = "cell-mismatch" if row.status != "match" else ""
            tableau_cells.append(
                f'<td class="num {mismatch_cls}">{_fmt_value(row.tableau_value) or "-"}</td>'
            )
            excel_cells.append(
                f'<td class="num {mismatch_cls}">{_fmt_value(row.excel_value) or "-"}</td>'
            )

            if row.tableau_value is not None and row.excel_value is not None:
                delta = row.tableau_value - row.excel_value
                delta_text = f"{delta:,.2f}"
            else:
                delta_text = "-"
            delta_cells.append(f'<td class="num {mismatch_cls}">{delta_text}</td>')

        matrix_rows_html.append(
            """
            <tr class=\"metric-band\">
              <td class=\"metric-name\" rowspan=\"3\">{metric}</td>
              <td class=\"source-label\">Tableau ARR</td>
              {tableau_cells}
            </tr>
            <tr>
              <td class=\"source-label\">Excel ARR</td>
              {excel_cells}
            </tr>
            <tr>
              <td class=\"source-label\">Delta (T-E)</td>
              {delta_cells}
            </tr>
            """.format(
                metric=metric,
                tableau_cells="".join(tableau_cells),
                excel_cells="".join(excel_cells),
                delta_cells="".join(delta_cells),
            ).strip()
        )

    period_headers_html = "".join(f"<th>{period}</th>" for period in periods)

    html = f"""<!DOCTYPE html>
<html lang=\"en\">
<head>
  <meta charset=\"UTF-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />
  <title>ARR Comparison Report - {scenario}</title>
  <style>
    :root {{
      --bg: #f4f6f8;
      --panel: #ffffff;
      --text: #0b1b2b;
      --muted: #5b6b7b;
      --ok-bg: #eaf7ef;
      --bad-bg: #ffe9e9;
      --bad-text: #8f1111;
      --border: #d7dee7;
    }}
    body {{
      margin: 0;
      background: linear-gradient(180deg, #edf2f7 0%, #f8fafc 100%);
      font-family: "Avenir Next", "Segoe UI", sans-serif;
      color: var(--text);
    }}
    .wrap {{
      max-width: 1400px;
      margin: 24px auto;
      padding: 0 16px;
    }}
    .header {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px 20px;
      margin-bottom: 14px;
    }}
    .meta {{
      color: var(--muted);
      font-size: 14px;
      margin-top: 6px;
    }}
    .badges {{
      display: flex;
      gap: 10px;
      margin-top: 10px;
      flex-wrap: wrap;
    }}
    .badge {{
      border-radius: 999px;
      padding: 6px 10px;
      font-size: 13px;
      border: 1px solid var(--border);
      background: #fff;
    }}
    .badge.bad {{
      background: var(--bad-bg);
      color: var(--bad-text);
      border-color: #f4c1c1;
    }}
    .table-wrap {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow: auto;
      margin-bottom: 16px;
    }}
    table {{
      border-collapse: collapse;
      width: 100%;
      min-width: 980px;
      font-size: 13px;
    }}
    thead th {{
      position: sticky;
      top: 0;
      background: #f0f4f8;
      z-index: 1;
    }}
    th, td {{
      border-bottom: 1px solid var(--border);
      padding: 8px 10px;
      text-align: left;
      white-space: nowrap;
    }}
    td.num {{
      text-align: right;
      font-variant-numeric: tabular-nums;
    }}
    tr.match {{
      background: #fff;
    }}
    tr.mismatch {{
      background: var(--bad-bg);
      color: #541515;
      font-weight: 600;
    }}
    .section-title {{
      margin: 10px 0;
      font-size: 18px;
    }}
    .matrix-table {{
      min-width: 1100px;
    }}
    .matrix-table .metric-name {{
      font-weight: 700;
      background: #f7f9fb;
      vertical-align: middle;
    }}
    .matrix-table .source-label {{
      color: var(--muted);
      font-weight: 600;
      background: #fbfcfe;
    }}
    .matrix-table tr.metric-band td {{
      border-top: 2px solid #ccd6e1;
    }}
    .cell-mismatch {{
      background: #ffd9d9;
      color: #7a0f0f;
      font-weight: 700;
    }}
    @media (max-width: 768px) {{
      .wrap {{
        margin: 12px auto;
      }}
      th, td {{
        padding: 7px 8px;
      }}
    }}
  </style>
</head>
<body>
  <div class=\"wrap\">
    <div class=\"header\">
      <h2>ARR Tableau vs Excel Comparison</h2>
      <div class=\"meta\">Scenario: {scenario} | Generated: {datetime.now(timezone.utc).isoformat()}</div>
      <div class=\"badges\">
        <div class=\"badge\">Total Rows: {len(rows)}</div>
        <div class=\"badge\">Matches: {match_count}</div>
        <div class=\"badge bad\">Mismatches: {mismatch_count}</div>
      </div>
    </div>

    <div class=\"table-wrap\">
      <table>
        <thead>
          <tr>
            <th>Metric</th>
            <th>Period</th>
            <th>Filters</th>
            <th>ARR (Tableau)</th>
            <th>ARR (Excel)</th>
            <th>Status</th>
            <th>Reason</th>
          </tr>
        </thead>
        <tbody>
          {''.join(tr_html)}
        </tbody>
      </table>
    </div>

    <h3 class=\"section-title\">ARR Schedule View (Side-by-Side)</h3>
    <div class=\"table-wrap\">
      <table class=\"matrix-table\">
        <thead>
          <tr>
            <th>Metric</th>
            <th>Source</th>
            {period_headers_html}
          </tr>
        </thead>
        <tbody>
          {''.join(matrix_rows_html)}
        </tbody>
      </table>
    </div>
  </div>
</body>
</html>
"""
    output.write_text(html, encoding="utf-8")
    return output
