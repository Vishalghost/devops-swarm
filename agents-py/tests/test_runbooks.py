import os, pathlib, tempfile
from runbooks import schema

def test_runbook_schema():
    d = tempfile.mkdtemp()
    p = pathlib.Path(d) / "rb.yaml"
    p.write_text("""
id: rb-test-001
title: "Test runbook"
severity: warning
match: { signals: [cpu], cloud: aws, resource: ecs_service }
remediate:
  auto: false
  steps:
    - action: notify
      args: { severity: info, summary: "test" }
""")
    os.environ["SWARM_RUNBOOK_DIR"] = d
    import importlib
    importlib.reload(schema)
    books = schema.load_all(force=True)
    assert len(books) == 1
    assert books[0].id == "rb-test-001"
    matches = schema.match("High CPU alarm", cloud="aws", resource="ecs_service")
    assert any(m.id == "rb-test-001" for m in matches)

def test_runbook_actions_registry():
    from runbooks import actions
    assert "notify" in actions.REGISTRY
    assert "scale_service" in actions.REGISTRY
    assert "lambda_rollback" in actions.REGISTRY
    assert "kubectl_rollout_restart" in actions.REGISTRY
