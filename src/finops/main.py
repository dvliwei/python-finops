#!/usr/bin/env python
"""
@author:liwei
@description
@license: Apache Licence
@file: main.py
@time: 2026/07/27
@contact: php.wei.li@gmail.com
@site:
@software: PyCharm
"""

from fastapi import FastAPI

app = FastAPI(title="FinOps API", description="API for FinOps operations", version="1.0.0")


@app.get("/health/live", tags=["Health"])
# 健康检查接口，返回状态为ok
def health_live() -> dict[str, str]:
    return {"status": "ok"}
