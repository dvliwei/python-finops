#!/usr/bin/env python
"""
@author:liwei
@description
@license: Apache Licence
@file: test_health.py
@time: 2026/07/27
@contact: php.wei.li@gmail.com
@site:
@software: PyCharm
"""

from fastapi.testclient import TestClient

from finops.main import app

client = TestClient(app)


def test_health_check_return_ok():
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
