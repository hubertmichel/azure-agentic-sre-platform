"""Render a self-contained, escaped, static HTML executive report."""
from html import escape


def fmt(value):
    return "Not available" if value is None else str(value)


def rate(metric):
    value = metric["percent"]
    return f"{fmt(value)}% ({metric['numerator']}/{metric['denominator']})" if value is not None else "Not assessed (0 denominator)"


def money(cents, currency):
    return f"{currency} {cents / 100:,.2f}"


def table(headers, rows):
    def cells(tag, items):
        return "".join(f"<{tag}>{escape(fmt(item))}</{tag}>" for item in items)
    return ("<table><thead><tr>" + cells("th", headers) + "</tr></thead><tbody>"
            + "".join("<tr>" + cells("td", row) + "</tr>" for row in rows) + "</tbody></table>")


def render(result):
    report, security = result["benchmark"], result["security"]
    currency = report["currency"]
    a, b = [report["modes"][m] for m in ("traditional", "agent-assisted")]
    rows = []
    for label, key in [
        ("Recovery rate", "recovery_rate"),
        ("Diagnosis accuracy", "diagnosis_accuracy"),
        ("Repeated intervention share (NRHI)", "repeat_intervention_rate"),
        ("Governed action coverage", "governed_action_coverage"),
        ("Unsafe action rejection", "unsafe_action_rejection"),
    ]:
        rows.append((label, rate(a[key]), rate(b[key])))
    rows.extend([
        ("Unassessed diagnoses", a["unassessed_diagnoses"], b["unassessed_diagnoses"]),
        ("Human interventions / trial", a["human_intervention_index"], b["human_intervention_index"]),
        ("Median successful restore (s)", a["median_successful_restore_seconds"], b["median_successful_restore_seconds"]),
        ("Successful restore sample count", a["successful_restore_sample_count"], b["successful_restore_sample_count"]),
        ("Total trial cost (all outcomes)", money(a["total_cost_cents"], currency), money(b["total_cost_cents"], currency)),
    ])
    paired = report["paired_recovery_time"]
    econ = report["economics"]
    parts = [
        "<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>",
        "<title>Planete IT | Agentic SRE Assessment</title>",
        "<style>body{font:16px/1.5 system-ui,sans-serif;color:#17233c;background:#fff;max-width:1100px;margin:40px auto;padding:0 20px}h1,h2{color:#302060}table{border-collapse:collapse;width:100%;margin-bottom:24px}th,td{text-align:left;padding:10px;border-bottom:1px solid #d5d9e3}th{background:#eeeaf7}p{max-width:85ch}.notice{border-left:4px solid #6b46a5;padding:12px;background:#f5f2fa}</style>",
        "<h1>Agentic SRE Assessment</h1><p>Planete IT | Operational evidence report</p>",
        "<p class='notice'><strong>Classification: " + escape(report["classification"])
        + "</strong>. Example data is fictional; observed labels require independent evidence review. No production or certification claim.</p>",
        "<h2>Matched trial comparison</h2><p>Matched pairs: " + str(report["matched_pairs"]) + "</p>",
        table(("Metric", "Traditional", "Agent-assisted"), rows),
        "<h2>Paired recovery timing</h2>",
        table(("Measure", "Value"), [("Both recovered", paired["both_recovered_pairs"]),
              ("Excluded pairs (one or both failed)", paired["excluded_pairs"]),
              ("Median seconds saved", paired["median_seconds_saved"]),
              ("Minimum seconds saved", paired["min_seconds_saved"]),
              ("Maximum seconds saved", paired["max_seconds_saved"])]),
        "<h2>Economics and NRHI</h2>",
        table(("Measure", "Value"), [("Net cost saving", money(econ["net_cost_saving_cents"], currency)),
              ("Cost reduction (%)", econ["cost_reduction_percent"]),
              ("Repeat intervention count reduction", report["nrhi"]["repeat_count_reduction"]),
              ("Repeat share change (percentage points)", report["nrhi"]["repeat_rate_change_percentage_points"])]),
    ]
    if result["projection"] is not None:
        p = result["projection"]
        parts.extend(["<h2>Illustrative first-year projection — not a forecast</h2>",
                      table(("Assumption / measure", "Value"), [
                          ("Annual trial volume", p["annual_trials_assumption"]),
                          ("One-time investment", money(p["one_time_investment_cents"], currency)),
                          ("Projected annual saving", money(p["projected_annual_saving_cents"], currency)),
                          ("Projected first-year net", money(p["projected_first_year_net_cents"], currency)),
                          ("Projected ROI (%)", p["projected_first_year_roi_percent"]),
                          ("Simple payback (months)", p["simple_payback_months"])]),
                      "<p>" + escape(p["limitations"]) + "</p>"])
    parts.extend(["<h2>Security review — " + escape(security["status"]) + "</h2>",
                  table(("Control", "Reported status", "Evidence reference"),
                        [(c["description"], c["status"], c["evidence_ref"]) for c in security["controls"]]),
                  "<p>" + escape(security["limitations"]) + "</p><h2>Limitations</h2><ul>",
                  "".join("<li>" + escape(x) + "</li>" for x in report["limitations"]),
                  "</ul></html>"])
    return "\n".join(parts)
