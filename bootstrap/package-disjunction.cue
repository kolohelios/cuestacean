package bootstrap

// A single pipe, not the ordinary logical-or operator.
#ScanProgram & {body: [{op: "if", condition: {op: "byteIn", bytes: [124]}, then: [{
	op: "if", condition: {op: "byteIn", ahead: 1, bytes: [124]}, else: [{op: "advance"}, {op: "setFlag", value: true}]
}]}]}
