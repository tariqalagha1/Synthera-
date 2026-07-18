"""Smoke test for MiningSourceRegistry."""
import sys
import importlib.util

# Load mining_types directly (bypasses __init__.py which needs scoring module)
spec_mt = importlib.util.spec_from_file_location(
    'mining_types', 'src/synthera/enterprise/mining/mining_types.py')
mt = importlib.util.module_from_spec(spec_mt)
sys.modules['mining_types'] = mt
sys.modules['synthera.enterprise.mining.mining_types'] = mt
spec_mt.loader.exec_module(mt)

spec_sr = importlib.util.spec_from_file_location(
    'source_registry', 'src/synthera/enterprise/mining/source_registry.py')
sr = importlib.util.module_from_spec(spec_sr)
spec_sr.loader.exec_module(sr)

MR = sr.MiningSourceRegistry
MSE = sr.MiningSourceError
MSAE = sr.MiningSourceAuthError
MST = mt.MiningSourceType
SAS = mt.SourceAuthorizationStatus
RF = mt.RefreshFrequency
RP = mt.RetentionPolicy

reg = MR()
reg.register_all()
assert len(reg) == 16, f"Expected 16, got {len(reg)}"

src = reg.register(
    source_name='Custom Tenant DB', tenant_id='tenant-001', owner='alice',
    source_type=MST.PROJECT_DATABASE, access_method='direct_db',
    authorization_status=SAS.AUTHORIZED, reliability_score=0.95,
    permitted_use=['mining'], retention_policy=RP.DELETE_AFTER_DAYS_90,
)
assert src.source_name == 'Custom Tenant DB'
assert src.is_authorized()

# Dedup
try:
    reg.register(source_name='Custom Tenant DB', tenant_id='tenant-001')
    assert False, "Should have raised"
except MSE:
    pass

# Auth
reg.validate_authorization(src.source_id)
unauth = reg.register(source_name='Restricted DB', tenant_id='tenant-001',
                       authorization_status=SAS.RESTRICTED)
print(f"DEBUG: unauth.source_id={unauth.source_id!r}, tenant={unauth.tenant_id!r}, name={unauth.source_name!r}")
print(f"DEBUG: all tenants: {[s.tenant_id for s in reg.list_all()]}")
print(f"DEBUG: tenant-001 count: {len(reg.list_by_tenant('tenant-001'))}")
try:
    reg.validate_authorization(unauth.source_id)
    assert False
except MSAE:
    pass

# Staleness
assert reg.is_stale(src.source_id)
reg.record_ingestion(src.source_id)
assert not reg.is_stale(src.source_id)

# Queries
assert len(reg.list_by_type(MST.PUBLIC_DATASET)) == 4
assert len(reg.list_by_tenant('tenant-001')) == 2
assert len(reg.list_by_authorization_status(SAS.RESTRICTED)) == 1
assert len(reg.list_stale()) >= 1

# Batch
batch = [
    {'source_name': 'CRM Export Q1', 'tenant_id': 'tenant-002',
     'source_type': MST.STRUCTURED_EXPORT, 'access_method': 'file_path'},
    {'source_name': 'Legacy DB Dump', 'tenant_id': 'tenant-002',
     'source_type': MST.PROJECT_DATABASE, 'access_method': 'direct_db'},
]
result = reg.register_from_config(batch)
assert len(result) == 2
assert len(reg.list_by_tenant('tenant-002')) == 2

# Batch dedup
try:
    reg.register_from_config([{'source_name': 'CRM Export Q1', 'tenant_id': 'tenant-002'}])
    assert False
except MSE:
    pass

# Fingerprints
fp = reg.compute_fingerprint(src.source_id)
assert len(fp) == 64
rfp = reg.compute_registry_fingerprint()
assert len(rfp) == 64

# to_dict
d = reg.to_dict()
assert d['source_count'] == 20

# require_authorization
good = reg.require_authorization(src.source_id)
assert good.source_name == 'Custom Tenant DB'
try:
    reg.require_authorization(unauth.source_id)
    assert False
except MSAE:
    pass

# Update auth
reg.update_authorization(unauth.source_id, SAS.AUTHORIZED)
assert reg.get(unauth.source_id).authorization_status == SAS.AUTHORIZED

# Audit
assert len(reg.get_audit_log()) > 0

# Dunders
assert len(reg) == 20
assert src.source_id in reg
assert 'nonexistent' not in reg

# Error classes
e = MSE("test error", source_id="abc-123")
assert e.source_id == "abc-123"
assert str(e) == "test error"
ae = MSAE("auth error", source_id="xyz")
assert isinstance(ae, MSE)

# Count summaries
assert isinstance(reg.count_by_type(), dict)
assert isinstance(reg.count_by_status(), dict)
assert len(reg.get_freshness_report()) == 20

# KeyError on missing
try:
    reg.get('nonexistent')
    assert False
except KeyError:
    pass

print("ALL TESTS PASSED")
