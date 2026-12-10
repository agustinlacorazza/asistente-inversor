"""Pruebas de `validar_url_publica_https` (DO-08, S-38, E29): fuentes propias sin SSRF."""

from __future__ import annotations

import socket
from unittest import mock

import pytest
from inversor.adaptadores.fuentes.noticias.urls import validar_url_publica_https
from inversor.nucleo.errores import HostNoPermitido


def test_rechaza_http():
    with pytest.raises(HostNoPermitido):
        validar_url_publica_https("http://ejemplo.test/rss")


def test_rechaza_localhost():
    with pytest.raises(HostNoPermitido):
        validar_url_publica_https("https://localhost/rss")


def test_rechaza_ip_privada_literal():
    with pytest.raises(HostNoPermitido):
        validar_url_publica_https("https://10.0.0.1/rss")


def test_rechaza_ip_loopback_literal():
    with pytest.raises(HostNoPermitido):
        validar_url_publica_https("https://127.0.0.1/rss")


def test_rechaza_cgnat_literal():
    with pytest.raises(HostNoPermitido):
        validar_url_publica_https("https://100.64.0.1/rss")


def test_rechaza_host_que_resuelve_a_loopback():
    with mock.patch(
        "socket.getaddrinfo",
        return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))],
    ):
        with pytest.raises(HostNoPermitido):
            validar_url_publica_https("https://medio-malicioso.test/rss")


def test_rechaza_puerto_no_443():
    with pytest.raises(HostNoPermitido):
        validar_url_publica_https("https://medio.test:8443/rss")


def test_rechaza_credenciales_embebidas():
    with pytest.raises(HostNoPermitido):
        validar_url_publica_https("https://usuario:clave@medio.test/rss")


def test_acepta_host_publico():
    with mock.patch(
        "socket.getaddrinfo",
        return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))],
    ):
        assert validar_url_publica_https("https://medio.test/rss") == "https://medio.test/rss"
