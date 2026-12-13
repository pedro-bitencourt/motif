// motif-cue answers questions about CUE programs with CUE's own Go API.
//
// One JSON request per line on stdin, one JSON answer per line on stdout.
// A request is {op, program, loads}: `program` is CUE text whose field `$out`
// (for entails: `$a` and `$b`) is the information asked about; `loads` maps
// identifiers the program uses to snapshots of CUE files read by Python at
// load time, loaded as CUE instances (modules and imports included) from a
// virtual directory, so the disk is never consulted. The evaluator has no
// constraint logic, application semantics or information model of its own:
// every answer is one CUE API call, or a walk that asks CUE at each node.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"

	"cuelang.org/go/cue"
	"cuelang.org/go/cue/cuecontext"
	"cuelang.org/go/cue/errors"
	"cuelang.org/go/cue/load"
	"cuelang.org/go/encoding/jsonschema"
)

type request struct {
	Op      string              `json:"op"`
	Program string              `json:"program"`
	Loads   map[string]snapshot `json:"loads"`
}

// snapshot: a module's (or a package's) files by relative path, and what to load from them.
type snapshot struct {
	Directory string            `json:"directory"`
	Argument  string            `json:"argument"` // "." for the directory's package, or a file name
	Files     map[string]string `json:"files"`
}

type answer struct {
	Answer any    `json:"answer"`
	Error  string `json:"error,omitempty"` // the program itself could not be built
}

var ctx = cuecontext.New() // one context: every value can meet every other
var top = ctx.CompileString("_")

func main() {
	in := bufio.NewScanner(os.Stdin)
	in.Buffer(make([]byte, 1<<20), 1<<26)
	out := json.NewEncoder(os.Stdout)
	for in.Scan() {
		var r request
		if err := json.Unmarshal(in.Bytes(), &r); err != nil {
			out.Encode(answer{Error: err.Error()})
			continue
		}
		out.Encode(ask(r))
	}
}

// ask answers one request. A panic inside CUE answers as an error for this request
// alone, so the process, and the questions after it, survive.
func ask(r request) (reply answer) {
	defer func() {
		if p := recover(); p != nil {
			reply = answer{Error: fmt.Sprintf("the evaluator failed on this question: %v", p)}
		}
	}()
	root, err := build(r)
	if err != nil {
		return answer{Error: err.Error()}
	}
	at := func(path string) cue.Value { return root.LookupPath(cue.ParsePath(path)) }
	v := at("$out")
	switch r.Op {
	case "validate": // structural errors; concrete: final values required, defaults selected
		return answer{Answer: messages(v.Validate())}
	case "concrete":
		return answer{Answer: messages(v.Validate(cue.Concrete(true)))}
	case "export":
		data, err := v.MarshalJSON()
		if err != nil {
			return answer{Error: strings.Join(messages(err), "; ")}
		}
		return answer{Answer: json.RawMessage(data)}
	case "determined":
		return answer{Answer: determined(v)}
	case "entails": // a ≤ b: every instance of a is an instance of b
		return answer{Answer: entails(at("$a"), at("$b"))}
	case "schema":
		expr, err := jsonschema.Generate(v, nil)
		if err != nil {
			return answer{Error: err.Error()}
		}
		data, err := ctx.BuildExpr(expr).MarshalJSON()
		if err != nil {
			return answer{Error: err.Error()}
		}
		return answer{Answer: json.RawMessage(data)}
	}
	return answer{Error: "unknown op " + r.Op}
}

// build compiles the program, with each loaded instance in scope under its identifier.
func build(r request) (cue.Value, error) {
	scope := ctx.CompileString("{}")
	for name, s := range r.Loads {
		root := "/motif-snapshot/" + name // virtual: only the overlay exists there
		overlay := map[string]load.Source{}
		for path, text := range s.Files {
			overlay[filepath.Join(root, path)] = load.FromString(text)
		}
		config := &load.Config{Dir: filepath.Join(root, s.Directory), Overlay: overlay}
		instances := load.Instances([]string{s.Argument}, config)
		if err := instances[0].Err; err != nil {
			return scope, err
		}
		scope = scope.FillPath(cue.MakePath(cue.Str(name)), ctx.BuildInstance(instances[0]))
	}
	root := ctx.CompileString(r.Program, cue.Scope(scope), cue.InferBuiltins(true))
	if !root.LookupPath(cue.ParsePath("$out")).Exists() && !root.LookupPath(cue.ParsePath("$a")).Exists() {
		return root, root.Err() // the program itself is malformed; a conflict inside it is an answer
	}
	return root, nil
}

// entails: CUE's subsumption of evaluated values, defaults not taken (Raw), closedness
// honoured. Subsume compares one value, so a disjunction is entailed when each
// alternative is; bottom, the least element, entails everything. Subsume does not
// follow `let` references, so Python binds names as fields. Two sound checks, either
// suffices: a ≤ a∧b resolves b's references through a (relations); b ⊒ a ignores
// a's fields b leaves open, which a∧b must re-subsume and CUE cannot always
// (`list.MinItems(1)` does not subsume itself).
func entails(a, b cue.Value) bool {
	if a.Validate() != nil {
		return true
	}
	if op, alternatives := a.Expr(); op == cue.OrOp {
		for _, alternative := range alternatives {
			if !entails(alternative, b) {
				return false
			}
		}
		return true
	}
	return a.Unify(b).Subsume(a.Unify(top), cue.Raw()) == nil || b.Subsume(a, cue.Raw()) == nil
}

// determined: a single value without relying on defaults, closed at every level.
func determined(v cue.Value) bool {
	if v.Err() != nil || !v.IsConcrete() {
		return false // a bottom, a bound, a type or a defaulted disjunction
	}
	switch v.Kind() {
	case cue.StructKind:
		fields, _ := v.Fields(cue.Optional(true))
		for fields.Next() {
			if fields.Selector().IsConstraint() || !determined(fields.Value()) {
				return false
			}
		}
		return !v.Allows(cue.AnyString) // an open struct admits more fields
	case cue.ListKind:
		items, _ := v.List()
		for items.Next() {
			if !determined(items.Value()) {
				return false
			}
		}
		return !v.Allows(cue.AnyIndex)
	}
	return true
}

// messages: CUE's errors, each as "path: message", relative to `$out`.
func messages(err error) []string {
	found := []string{}
	for _, e := range errors.Errors(err) {
		format, args := e.Msg()
		path := strings.Join(e.Path(), ".")
		path = strings.TrimPrefix(strings.TrimPrefix(path, "$out"), ".")
		found = append(found, strings.TrimPrefix(path+": "+fmt.Sprintf(format, args...), ": "))
	}
	return found
}
