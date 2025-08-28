"""
配置管理模块
统一管理应用的所有配置参数，支持环境变量和默认值
"""
import os
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

@dataclass
class ServerConfig:
    """服务器配置"""
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = True
    workers: int = 1

@dataclass
class APIConfig:
    """API配置"""
    target_base_url: str = "http://localhost:11434"
    request_timeout: int = 600

@dataclass
class TelemetryConfig:
    """遥测配置"""
    service_name: str = "api-proxy"
    otlp_endpoint: str = "http://localhost:4317"
    traces_sampler: str = "always_on"
    traces_exporter: str = "otlp"

@dataclass
class AppConfig:
    """应用总配置"""
    server: ServerConfig
    api: APIConfig
    telemetry: TelemetryConfig
    
    @classmethod
    def from_env(cls) -> 'AppConfig':
        """从环境变量创建配置"""
        return cls(
            server=ServerConfig(
                host=os.getenv("HOST", "0.0.0.0"),
                port=int(os.getenv("PORT", "8000")),
                reload=os.getenv("RELOAD", "true").lower() == "true",
                workers=int(os.getenv("WORKERS", "1"))
            ),
            api=APIConfig(
                target_base_url=os.getenv("TARGET_API_BASE_URL", "http://localhost:11434"),
                request_timeout=int(os.getenv("REQUEST_TIMEOUT", "600"))
            ),
            telemetry=TelemetryConfig(
                service_name=os.getenv("OTEL_SERVICE_NAME", "api-proxy"),
                otlp_endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"),
                traces_sampler=os.getenv("OTEL_TRACES_SAMPLER", "always_on"),
                traces_exporter=os.getenv("OTEL_TRACES_EXPORTER", "otlp")
            )
        )
    
    def update_from_args(self, **kwargs) -> 'AppConfig':
        """从命令行参数更新配置"""
        # 更新服务器配置
        if 'host' in kwargs and kwargs['host'] is not None:
            self.server.host = kwargs['host']
        if 'port' in kwargs and kwargs['port'] is not None:
            self.server.port = kwargs['port']
        if 'reload' in kwargs and kwargs['reload'] is not None:
            self.server.reload = kwargs['reload']
        if 'workers' in kwargs and kwargs['workers'] is not None:
            self.server.workers = kwargs['workers']
            
        # 更新API配置
        if 'target_url' in kwargs and kwargs['target_url'] is not None:
            self.api.target_base_url = kwargs['target_url']
        if 'timeout' in kwargs and kwargs['timeout'] is not None:
            self.api.request_timeout = kwargs['timeout']
            
        # 更新遥测配置
        if 'service_name' in kwargs and kwargs['service_name'] is not None:
            self.telemetry.service_name = kwargs['service_name']
        if 'otlp_endpoint' in kwargs and kwargs['otlp_endpoint'] is not None:
            self.telemetry.otlp_endpoint = kwargs['otlp_endpoint']
            
        return self

# 全局配置实例
config: Optional[AppConfig] = None

def get_config() -> AppConfig:
    """获取全局配置实例"""
    global config
    if config is None:
        config = AppConfig.from_env()
    return config

def set_config(new_config: AppConfig) -> None:
    """设置全局配置实例"""
    global config
    config = new_config