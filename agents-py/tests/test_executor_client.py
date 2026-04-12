from tools.executor_client import run_shell, terraform

def test_bin_not_allowed():
    r = run_shell(["rm", "-rf", "/tmp/x"])
    assert "not allowed" in r.get("stderr", "")

def test_shell_meta_blocked():
    r = run_shell(["aws", "logs", "--log-group-name", "x;rm -rf /"])
    assert "forbidden" in r.get("stderr", "")

def test_tf_bad_action():
    r = terraform("delete", "/terraform/modules/aws/vpc")
    assert "not allowed" in r.get("stderr", "")

def test_tf_path_traversal():
    r = terraform("plan", "/terraform/../../etc")
    assert "not allowed" in r.get("stderr", "")

def test_tf_var_shell_meta():
    r = terraform("plan", "/terraform/modules/aws/vpc", {"name": "x;ls"})
    assert "forbidden" in r.get("stderr", "")
