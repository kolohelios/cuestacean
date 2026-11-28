package bootstrap

// Package-only prefix before a string literal. Infix * remains multiplication.
#ScanProgram & {body: [{op: "if", condition: {op: "and", left: {op: "byteIn", bytes: [42]}, right: {op: "byteIn", ahead: 1, bytes: [34]}}, then: [
	{op: "advance"}, {op: "setFlag", value: true},
]}]}
