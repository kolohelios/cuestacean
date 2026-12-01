package repopolicy

#RepoPolicy & {
	defaultBranch: "main"
	merge: {
		rebase:              true
		merge:               false
		squash:              false
		deleteBranchOnMerge: true
		autoMerge:           true
	}
	issues: true
	handAuthoredWorkflows: ["upstream-conformance-report.yml"]
	branchProtection: {
		requiredChecks: ["cuestacean validate"]
		strictStatusChecks: false
		allowForcePush:     false
		allowDeletion:      false
	}
	security: dependabotAlerts: true
}
