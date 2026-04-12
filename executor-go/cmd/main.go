// Executor daemon: HTTP JSON API centralizing terraform / aws / docker subprocess
// execution. Hardened: shared-token auth, argv allowlist, body size cap, localhost
// bind by default. Python orchestrator hits this over HTTP.
package main

import (
	"bufio"
	"context"
	"crypto/subtle"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"os/exec"
	"strings"
	"time"
)

// --- security ---------------------------------------------------------------

// Only these first-argv values are allowed. Anything else → 400.
var allowedBins = map[string]bool{
	"terraform": true, "aws": true, "docker": true, "git": true,
	"gcloud": true, "az": true, "curl": true,
}

const maxBody = 1 << 20 // 1 MiB

func auth(r *http.Request) bool {
	want := os.Getenv("EXECUTOR_TOKEN")
	if want == "" {
		return false // refuse if operator forgot to set a token
	}
	got := r.Header.Get("X-Executor-Token")
	return subtle.ConstantTimeCompare([]byte(got), []byte(want)) == 1
}

func guard(w http.ResponseWriter, r *http.Request) bool {
	if !auth(r) {
		http.Error(w, "unauthorized", 401)
		return false
	}
	r.Body = http.MaxBytesReader(w, r.Body, maxBody)
	return true
}

func safeArgv(argv []string) error {
	if len(argv) == 0 {
		return fmt.Errorf("empty argv")
	}
	if !allowedBins[argv[0]] {
		return fmt.Errorf("binary not allowed: %s", argv[0])
	}
	for _, a := range argv {
		// reject shell metacharacters — exec.Command doesn't invoke a shell, but
		// operators sometimes pipe output through one; belt-and-suspenders.
		if strings.ContainsAny(a, ";|&`$\n") {
			return fmt.Errorf("forbidden character in arg: %q", a)
		}
	}
	return nil
}

// --- handlers ---------------------------------------------------------------

type runReq struct {
	Argv []string          `json:"argv"`
	Cwd  string            `json:"cwd"`
	Env  map[string]string `json:"env"`
}
type runResp struct {
	Code   int    `json:"code"`
	Stdout string `json:"stdout"`
	Stderr string `json:"stderr"`
}
type tfReq struct {
	Action string            `json:"action"`
	Module string            `json:"module"`
	Vars   map[string]string `json:"vars"`
}

var allowedTFActions = map[string]bool{
	"init": true, "plan": true, "apply": true, "destroy": true, "validate": true, "output": true,
}

func runHandler(w http.ResponseWriter, r *http.Request) {
	if !guard(w, r) {
		return
	}
	var req runReq
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		http.Error(w, err.Error(), 400)
		return
	}
	if err := safeArgv(req.Argv); err != nil {
		http.Error(w, err.Error(), 400)
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), 10*time.Minute)
	defer cancel()
	cmd := exec.CommandContext(ctx, req.Argv[0], req.Argv[1:]...)
	cmd.Dir = req.Cwd
	cmd.Env = os.Environ()
	for k, v := range req.Env {
		cmd.Env = append(cmd.Env, k+"="+v)
	}
	out, err := cmd.CombinedOutput()
	resp := runResp{Stdout: string(out)}
	if ee, ok := err.(*exec.ExitError); ok {
		resp.Code = ee.ExitCode()
		resp.Stderr = err.Error()
	} else if err != nil {
		resp.Code = -1
		resp.Stderr = err.Error()
	}
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(resp)
}

func streamHandler(w http.ResponseWriter, r *http.Request) {
	if !guard(w, r) {
		return
	}
	var req runReq
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		http.Error(w, err.Error(), 400)
		return
	}
	if err := safeArgv(req.Argv); err != nil {
		http.Error(w, err.Error(), 400)
		return
	}
	flusher, _ := w.(http.Flusher)
	w.Header().Set("Content-Type", "text/event-stream")
	w.Header().Set("Cache-Control", "no-cache")
	cmd := exec.Command(req.Argv[0], req.Argv[1:]...)
	cmd.Dir = req.Cwd
	stdout, _ := cmd.StdoutPipe()
	cmd.Stderr = cmd.Stdout
	if err := cmd.Start(); err != nil {
		fmt.Fprintf(w, "data: {\"error\":\"%s\"}\n\n", err)
		return
	}
	s := bufio.NewScanner(stdout)
	for s.Scan() {
		fmt.Fprintf(w, "data: %s\n\n", s.Text())
		if flusher != nil {
			flusher.Flush()
		}
	}
	_ = cmd.Wait()
	fmt.Fprint(w, "data: [done]\n\n")
}

func tfHandler(w http.ResponseWriter, r *http.Request) {
	if !guard(w, r) {
		return
	}
	var req tfReq
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		http.Error(w, err.Error(), 400)
		return
	}
	if !allowedTFActions[req.Action] {
		http.Error(w, "tf action not allowed: "+req.Action, 400)
		return
	}
	// Module must live under the configured modules root — prevents path traversal.
	root := os.Getenv("TF_MODULES_ROOT")
	if root == "" {
		root = "/terraform"
	}
	if !strings.HasPrefix(req.Module, root) || strings.Contains(req.Module, "..") {
		http.Error(w, "module path not allowed", 400)
		return
	}
	argv := []string{"terraform", "-chdir=" + req.Module, req.Action, "-no-color"}
	if req.Action == "apply" || req.Action == "destroy" {
		argv = append(argv, "-auto-approve")
	}
	for k, v := range req.Vars {
		if strings.ContainsAny(k+v, ";|&`$\n") {
			http.Error(w, "forbidden character in tf var", 400)
			return
		}
		argv = append(argv, "-var", k+"="+v)
	}
	cmd := exec.Command(argv[0], argv[1:]...)
	out, err := cmd.CombinedOutput()
	resp := runResp{Stdout: string(out)}
	if err != nil {
		resp.Code = 1
		resp.Stderr = err.Error()
	}
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(resp)
}

func describeHandler(w http.ResponseWriter, r *http.Request) {
	if !guard(w, r) {
		return
	}
	svc := r.URL.Query().Get("service")
	region := r.URL.Query().Get("region")
	if region == "" {
		region = os.Getenv("AWS_REGION")
	}
	if region == "" {
		region = "us-east-1"
	}
	var args []string
	switch svc {
	case "ec2":
		args = []string{"ec2", "describe-instances"}
	case "rds":
		args = []string{"rds", "describe-db-instances"}
	case "lambda":
		args = []string{"lambda", "list-functions"}
	case "s3":
		args = []string{"s3api", "list-buckets"}
	case "ecs":
		args = []string{"ecs", "list-clusters"}
	case "eks":
		args = []string{"eks", "list-clusters"}
	case "iam":
		args = []string{"iam", "list-roles"}
	default:
		http.Error(w, "unsupported service: "+svc, 400)
		return
	}
	args = append(args, "--region", region, "--output", "json")
	out, _ := exec.Command("aws", args...).CombinedOutput()
	w.Header().Set("Content-Type", "application/json")
	s := string(out)
	if strings.HasPrefix(s, "{") || strings.HasPrefix(s, "[") {
		_, _ = w.Write(out)
	} else {
		_ = json.NewEncoder(w).Encode(map[string]string{"raw": s})
	}
}

func main() {
	if os.Getenv("EXECUTOR_TOKEN") == "" {
		log.Fatal("EXECUTOR_TOKEN must be set (32+ random bytes)")
	}
	mux := http.NewServeMux()
	mux.HandleFunc("/run", runHandler)
	mux.HandleFunc("/stream", streamHandler)
	mux.HandleFunc("/terraform", tfHandler)
	mux.HandleFunc("/describe", describeHandler)
	mux.HandleFunc("/health", func(w http.ResponseWriter, _ *http.Request) { fmt.Fprintln(w, "ok") })

	// Default: bind loopback only. Set EXECUTOR_ADDR=0.0.0.0:50051 to expose.
	addr := "127.0.0.1:50051"
	if v := os.Getenv("EXECUTOR_ADDR"); v != "" {
		addr = v
	}
	srv := &http.Server{
		Addr:              addr,
		Handler:           mux,
		ReadHeaderTimeout: 10 * time.Second,
		ReadTimeout:       30 * time.Second,
		WriteTimeout:      15 * time.Minute,
	}
	log.Printf("executor listening on %s (token auth enabled)", addr)
	log.Fatal(srv.ListenAndServe())
}
