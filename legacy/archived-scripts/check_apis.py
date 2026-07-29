"""Quick API check for all 8 hardening modules."""
import sys
sys.path.insert(0, '/data/workspace/vision-alfa')

from guard.file_integrity_monitor import get_fim
from guard.env_auditor import get_env_auditor
from guard.credential_isolation import get_credential_isolation
from guard.jit_access import get_jit_access
from guard.execution_control import get_execution_control
from guard.rootkit_detector import get_rootkit_detector
from guard.auto_remediation import get_auto_remediation
from guard.correlation_engine import get_correlation_engine

checks = [
    ("fim", get_fim),
    ("env_auditor", get_env_auditor),
    ("cred_isolation", get_credential_isolation),
    ("jit", get_jit_access),
    ("exec_ctrl", get_execution_control),
    ("rootkit", get_rootkit_detector),
    ("remediation", get_auto_remediation),
    ("correlation", get_correlation_engine),
]

for name, getter in checks:
    obj = getter()
    cls_name = type(obj).__name__
    activatable = hasattr(obj, 'activate')
    deactivatable = hasattr(obj, 'deactivate')
    has_active = hasattr(obj, 'active')
    print(f"{name}: {cls_name} activate={activatable} deactivate={deactivatable} active_prop={has_active}")
    if has_active:
        print(f"  active value: {obj.active}")
    # Show non-private methods
    methods = [m for m in dir(obj) if not m.startswith('_') and callable(getattr(obj, m))]
    print(f"  methods: {methods[:15]}...")
    print()
