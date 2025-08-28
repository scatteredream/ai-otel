"""
安装配置文件
支持将项目安装为可执行的ai-otel命令
"""
from setuptools import setup, find_packages
import os

# 读取README文件
def read_readme():
    readme_path = os.path.join(os.path.dirname(__file__), "README.md")
    if os.path.exists(readme_path):
        with open(readme_path, "r", encoding="utf-8") as f:
            return f.read()
    return "通用API代理服务，使用OpenTelemetry链路追踪包装任何HTTP API"

# 读取requirements文件
def read_requirements():
    requirements_path = os.path.join(os.path.dirname(__file__), "requirements.txt")
    if os.path.exists(requirements_path):
        with open(requirements_path, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]
    return [
        "fastapi>=0.104.0",
        "uvicorn[standard]>=0.24.0",
        "httpx>=0.25.0",
        "opentelemetry-api>=1.21.0",
        "opentelemetry-sdk>=1.21.0",
        "opentelemetry-exporter-otlp-proto-grpc>=1.21.0",
        "opentelemetry-instrumentation-fastapi>=0.42b0",
        "opentelemetry-instrumentation-httpx>=0.42b0",
        "python-dotenv>=1.0.0",
    ]

setup(
    name="ai-otel",
    version="0.2.0",
    description="通用API代理服务，使用OpenTelemetry链路追踪包装任何HTTP API",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    author="AI-OTEL Team",
    author_email="contact@ai-otel.com",
    url="https://github.com/ai-otel/api-proxy",
    packages=find_packages(),
    include_package_data=True,
    install_requires=read_requirements(),
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "ai-otel=app.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Internet :: WWW/HTTP :: HTTP Servers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: System :: Monitoring",
    ],
    keywords="api proxy opentelemetry tracing monitoring fastapi",
    project_urls={
        "Bug Reports": "https://github.com/ai-otel/api-proxy/issues",
        "Source": "https://github.com/ai-otel/api-proxy",
        "Documentation": "https://github.com/ai-otel/api-proxy/blob/main/README.md",
    },
)