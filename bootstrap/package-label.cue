package bootstrap

import "list"

// Package-only declaration names. A lone # must not become a label.
#ScanProgram & {body: list.Concat([[{op: "if", condition: {op: "byteIn", bytes: [35]}, then: [{op: "advance"}]}], #FileLabel])}
