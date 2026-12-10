from unittest.mock import AsyncMock

import pytest

from print_monitor.snmp import SNMPError, snmp_get


def test_v3_requires_auth_priv(monkeypatch):
    for key in ("USER", "AUTH_KEY", "PRIV_KEY"):
        monkeypatch.delenv("SNMP_V3_" + key, raising=False)
    with pytest.raises(SNMPError, match="SNMPv3"):
        snmp_get("127.0.0.1", "1.3.6.1.2.1.1.3.0", version="3")


def test_v3_get_uses_sha256_and_aes(monkeypatch):
    api = pytest.importorskip("pysnmp.hlapi.v3arch.asyncio")
    types = pytest.importorskip("pyasn1.type.univ")
    oid = "1.3.6.1.2.1.1.3.0"
    monkeypatch.setenv("SNMP_V3_USER", "test-user")
    monkeypatch.setenv("SNMP_V3_AUTH_KEY", "test-auth-pass")
    monkeypatch.setenv("SNMP_V3_PRIV_KEY", "test-priv-pass")
    monkeypatch.setattr(api.UdpTransportTarget, "create", AsyncMock(return_value=object()))
    bindings = [(types.ObjectIdentifier(oid), types.Integer(24))]
    get_cmd = AsyncMock(return_value=(None, 0, 0, bindings))
    monkeypatch.setattr(api, "get_cmd", get_cmd)
    assert snmp_get("127.0.0.1", oid, version="3") == 24
    credentials = get_cmd.await_args.args[1]
    assert credentials.authentication_protocol == api.USM_AUTH_HMAC192_SHA256
    assert credentials.privacy_protocol == api.USM_PRIV_CFB128_AES
