// Private #401 witness for the exact v0.18 candidate ADT. Not a source fixture.
package adt

import (
	"reflect"
	"slices"
	"testing"
)

func TestCuestaceanCandidateReplacement(t *testing.T) {
	for _, tc := range []struct {
		name    string
		replace bool
	}{
		{"replace-existing", true},
		{"keep-existing", false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			// These are direct, finalized vertices, with no conjuncts, tasks,
			// arcs or indirections to evaluate. Slot zero forces a rejected
			// comparison before the two structs differing only in closedness.
			ctx := &OpContext{}
			attach := func(v *Vertex, current, original defaultMode) *nodeContext {
				v.state = ctx.newNodeContext(v)
				v.state.defaultMode, v.state.origDefaultMode = current, original
				return v.state
			}
			num := &Num{K: IntKind}
			num.X.SetInt64(17)
			first := attach(&Vertex{BaseValue: num, status: finalized}, maybeDefault, notDefault)
			openVertex := &Vertex{BaseValue: &StructMarker{}, status: finalized}
			closedVertex := &Vertex{BaseValue: &StructMarker{}, status: finalized, ClosedNonRecursive: true}
			open := attach(openVertex, notDefault, maybeDefault)
			closed := attach(closedVertex, isDefault, notDefault)
			if isClosed(openVertex) || !isClosed(closedVertex) {
				t.Fatal("fixture does not differ in local closedness")
			}
			existing, incoming := open, closed
			if tc.replace {
				existing, incoming = closed, open
			}
			dst := []*nodeContext{first, existing}

			if err := CuestaceanTraceEqualityStart(); err != nil {
				t.Fatal(err)
			}
			t.Cleanup(func() {
				if cuestaceanCapture != nil {
					_, _ = CuestaceanTraceStop()
				}
			})
			// Supply only the surrounding batch hooks. Append and comparison
			// events must come from the live instrumented ADT, not this test.
			id := cuestaceanTraceEnter()
			cuestaceanTraceRunMode(id, int(finalize))
			cuestaceanTraceTrials(id, nil, true, true)
			c := cuestaceanCapture
			if c.err != nil || c.stages[id] != 1 {
				t.Fatal("fixture did not enter a healthy stage-1 batch", c.err)
			}
			got := appendDisjunct(ctx, dst, incoming)
			if len(got) != 2 || &got[1] != &dst[1] || got[0] != first || got[1] != open {
				t.Fatal("open context did not survive in original destination slot 1")
			}
			survivor := got[1]
			if survivor.node != openVertex || openVertex.state != survivor || closedVertex.state != nil {
				t.Fatal("did not keep the open vertex and detach the closed context")
			}
			if survivor.defaultMode != isDefault || survivor.origDefaultMode != maybeDefault {
				t.Fatalf("survivor current/original = %v/%v, want default/maybe", survivor.defaultMode, survivor.origDefaultMode)
			}
			t.Log("slot 1: open context survives; closed context detached; current/original = default/maybe")

			// Handwritten pre-promotion snapshots, not facts derived from the
			// surviving vertex or serialized trace output.
			maybe, not := CuestaceanTraceMode("maybe"), CuestaceanTraceMode("not")
			i := int64(17)
			firstResult := CuestaceanTraceResult{Mode: "maybe", OriginalMode: &not, Value: &i}
			openBefore := CuestaceanTraceResult{Mode: "not", OriginalMode: &maybe}
			closedBefore := CuestaceanTraceResult{Mode: "default", OriginalMode: &not}
			want := CuestaceanTraceAppend{
				Candidate: closedBefore, Index: 1, Kind: "final",
				Comparisons: []CuestaceanTraceComparison{
					{Index: 0, Kind: "final", Existing: firstResult},
					{Index: 1, Kind: "final", Existing: openBefore, Accepted: true},
				},
			}
			var pending []int
			if tc.replace {
				// An unfinished event's zero Index is not a destination index.
				want.Candidate, want.Index, want.Kind = openBefore, 0, ""
				want.Comparisons[1].Existing, want.Comparisons[1].Accepted = closedBefore, false
				pending = []int{0}
			}
			phase := c.batches[id].Phase
			if c.err != nil || phase == nil || phase.RunMode != "finalize" ||
				!reflect.DeepEqual(phase.Appends, []CuestaceanTraceAppend{want}) ||
				!slices.Equal(c.pending[id], pending) {
				t.Fatalf("unexpected pre-Results v4 state: phase=%+v pending=%v err=%v", phase, c.pending[id], c.err)
			}

			cuestaceanTraceResults(id, got)
			if c.depth != 0 {
				t.Fatal("Results did not balance the batch")
			}
			if tc.replace {
				sticky := c.err
				if sticky == nil || sticky.Error() != "incomplete trace equality phase" {
					t.Fatal("pending replacement diagnostic:", sticky)
				}
				// A later batch cannot clear the error or add snapshots.
				batches, records := len(c.batches), c.records
				next := cuestaceanTraceEnter()
				cuestaceanTraceRunMode(next, int(finalize))
				cuestaceanTraceTrials(next, nil, true, true)
				cuestaceanTraceResults(next, got)
				if c.err != sticky || len(c.batches) != batches || c.records != records || c.depth != 0 {
					t.Fatal("replacement diagnostic did not stay sticky and balanced")
				}
				b, err := CuestaceanTraceStop()
				if err != sticky || b != nil || cuestaceanCapture != nil {
					t.Fatal("failed capture did not return the original error and no batches, or did not detach", err)
				}
				t.Logf("v4 diagnostic failure (not a trace result): %s; sticky, no batches returned", err)
				return
			}

			b, err := CuestaceanTraceStop()
			wantResults := []CuestaceanTraceResult{firstResult, {Mode: "default", OriginalMode: &maybe}}
			if err != nil || cuestaceanCapture != nil || len(b) != 1 || !reflect.DeepEqual(b[0].Results, wantResults) {
				t.Fatal("keep-existing did not finish with the post-promotion results", b, err)
			}
			t.Log("v4 reverse control: final comparison accepted at slot 1, no pending event")
		})
	}
}
