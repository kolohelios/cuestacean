package bootstrap

import "list"

let Start = list.Concat([list.Range(65, 91, 1), list.Range(97, 123, 1)])
let Continue = list.Concat([Start, list.Range(48, 58, 1), [95]])
#ScanProgram & {body: [{op: "if", condition: {op: "byteIn", bytes: Start}, then: [
	{op: "advance"}, {op: "while", condition: {op: "byteIn", bytes: Continue}, body: [{op: "advance"}]}, {
		op: "if", condition: {op: "and", left: {op: "byteIn", bytes: [46]}, right: {op: "byteIn", ahead: 1, bytes: [35]}}
		then: [{op: "advance"}, {op: "advance"}, {
			op: "if", condition: {op: "byteIn", bytes: Start}, then: [
				{op: "advance"}, {op: "while", condition: {op: "byteIn", bytes: Continue}, body: [{op: "advance"}]},
				{op: "setFlag", value: true},
			]
		}]
	},
]}]}
