# Evidence collection

Do not commit raw transcripts, connection strings, Azure resource IDs, identity IDs, credentials or customer information. Store raw evidence outside the repository. Only redacted summaries explicitly reviewed for publication may be committed. Copy the example template to a private location and fill it with actual trial observations. Null denotes unmeasured data and must not be interpreted as zero.

```bash
python tools/validate_evidence.py /path/to/private-summary.json
```

The validator checks consistency of submitted observations against the lab gates; it does not authenticate evidence, verify Azure permissions or prove that a live trial occurred. An independent reviewer must inspect the original query results, timestamps, role assignments, audit and activity logs. A failed gate is a valid experiment outcome. Do not manufacture evidence to make the gate pass.

For candidate and stable-release review, use [release-readiness.example.json](release-readiness.example.json) and [the acceptance procedure](../docs/release-acceptance.md). The empty example marks no gate as passed.
