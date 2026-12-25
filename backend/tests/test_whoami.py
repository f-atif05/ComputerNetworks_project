from app.origin import classify

API = "/api/v1"


def test_whoami_local(new_client):
    d = new_client("127.0.0.1").get(f"{API}/whoami").json()["data"]
    assert d["client_ip"] == "127.0.0.1" and d["origin"] == "local" and d["complaint_tag"] == "campus"


def test_whoami_own_lan_ip_is_local(new_client):
    d = new_client("192.168.1.10").get(f"{API}/whoami").json()["data"]  # SERVER_IP in tests
    assert d["origin"] == "local"


def test_whoami_remote(new_client):
    d = new_client("203.0.113.5").get(f"{API}/whoami").json()["data"]
    assert d["origin"] == "remote" and d["complaint_tag"] == "outside"
    assert d["server_ip"] == "192.168.1.10"


def test_whoami_proxy_headers(new_client):
    d = new_client("192.168.46.10").get(
        f"{API}/whoami",
        headers={
            "X-Real-IP": "192.168.46.1",
            "X-Forwarded-For": "192.168.46.1, 192.168.46.10",
        },
    ).json()["data"]
    assert d["client_host"] == "192.168.46.10"
    assert d["client_ip"] == "192.168.46.10"
    assert d["x_real_ip"] == "192.168.46.1"
    assert d["x_forwarded_for"] == "192.168.46.1, 192.168.46.10"


def test_classify_helper():
    assert classify("127.0.0.1") == "LOCAL"
    assert classify("::ffff:127.0.0.1") == "LOCAL"
    assert classify("10.0.0.9", "10.0.0.9") == "LOCAL"
    assert classify("10.0.0.9", "10.0.0.1") == "REMOTE"
    assert classify("not-an-ip") == "REMOTE"


def test_health(new_client):
    d = new_client().get(f"{API}/health").json()["data"]
    assert d["database"] is True and d["ip"] == "192.168.1.10" and d["hostname"]


def test_unknown_route_uses_same_json_format(new_client):
    r = new_client().get(f"{API}/nope")
    assert r.status_code == 404 and r.json()["success"] is False