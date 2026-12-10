"""Transporte SNMPv3 com autenticação SHA-256 e privacidade AES-128."""

import asyncio

from .config import snmp_v3_credentials


def read_v3(host: str, oid: str, port: int, timeout: float, retries: int) -> int | bytes:
    from .snmp import SNMPError, SNMPTimeout

    try:
        credentials = snmp_v3_credentials()
    except ValueError as error:
        raise SNMPError(str(error)) from None

    try:
        return asyncio.run(
            asyncio.wait_for(
                _get(host, oid, port, timeout, retries, credentials),
                timeout=5 + timeout * (retries + 1) * 2,
            )
        )
    except ImportError:
        raise SNMPError("Instale o extra snmpv3 para usar este protocolo.") from None
    except TimeoutError:
        raise SNMPTimeout(f"Sem resposta SNMPv3 de {host}:{port}.") from None
    except OSError:
        raise SNMPError(f"Não foi possível consultar {host} via SNMPv3.") from None


async def _get(host, oid, port, timeout, retries, credentials):
    from pyasn1.type.univ import Integer
    from pysnmp.hlapi.v3arch import asyncio as snmp
    from pysnmp.proto import errind

    from .snmp import SNMPError

    engine = snmp.SnmpEngine()
    target_class = snmp.Udp6TransportTarget if ":" in host else snmp.UdpTransportTarget
    try:
        target = await target_class.create((host, port), timeout=timeout, retries=retries)
        error, status, _, bindings = await snmp.get_cmd(
            engine,
            snmp.UsmUserData(
                *credentials,
                authProtocol=snmp.USM_AUTH_HMAC192_SHA256,
                privProtocol=snmp.USM_PRIV_CFB128_AES,
            ),
            target,
            snmp.ContextData(),
            snmp.ObjectType(snmp.ObjectIdentity(oid)),
            lookupMib=False,
        )
    finally:
        engine.close_dispatcher()
    if isinstance(error, errind.RequestTimedOut):
        raise TimeoutError
    if error or status or len(bindings) != 1:
        raise SNMPError("Consulta SNMPv3 recusada ou resposta inválida.")
    response_oid, value = bindings[0]
    if response_oid.prettyPrint() != oid.lstrip("."):
        raise SNMPError("Resposta SNMPv3 retornou outro OID.")
    if isinstance(value, Integer):
        return int(value)
    if hasattr(value, "asOctets"):
        return value.asOctets()
    raise SNMPError("OID ausente ou com tipo inesperado.")
