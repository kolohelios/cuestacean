"""Independent Module fixture shared by the candidate verifier replays."""

import json
import re


def expected(test):
    # Read the independently authored Rust literals, never the Module owner or an export.
    text = test.decode()
    header, = re.findall(r'const HEADER: &str = concat!\(\n(.*?)\n\);', text, re.S)
    footer, = re.findall(r'const FOOTER: &str = (".*?");\n', text)
    parts = json.loads("[" + header + "]")
    return [
        {"op": "text", "value": "".join(parts) + "\n"}, {"op": "firstRule"},
        {"op": "whileRules", "body": [{"op": "kind"}, {"op": "text", "value": " => "},
                                       {"op": "expression"}, {"op": "text", "value": ",\n"}, {"op": "nextRule"}]},
        {"op": "text", "value": json.loads(footer)},
    ]
