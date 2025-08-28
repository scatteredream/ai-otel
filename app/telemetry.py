"""
OpenTelemetry配置模块，用于设置和初始化链路追踪
"""
import os
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

def setup_telemetry(app=None, service_name="openai-api-wrapper"):
    """
    设置OpenTelemetry链路追踪
    
    Args:
        app: FastAPI应用实例
        service_name: 服务名称
    """
    # 创建资源信息
    resource = Resource.create({"service.name": service_name})
    
    # 创建TracerProvider
    tracer_provider = TracerProvider(resource=resource)
    
    # 配置OTLP导出器
    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
    otlp_exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
    
    # 添加SpanProcessor
    tracer_provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
    
    # 设置全局TracerProvider
    trace.set_tracer_provider(tracer_provider)
    
    # 获取tracer
    tracer = trace.get_tracer(__name__)
    
    # 如果提供了FastAPI应用，则进行插装
    if app:
        FastAPIInstrumentor.instrument_app(app)
    
    # 插装HTTPX客户端
    HTTPXClientInstrumentor().instrument()
    
    return tracer

def create_span(name, parent_span=None):
    """
    创建一个新的span
    
    Args:
        name: span名称
        parent_span: 父span
        
    Returns:
        新创建的span
    """
    tracer = trace.get_tracer(__name__)
    
    if parent_span:
        context = trace.set_span_in_context(parent_span)
        return tracer.start_span(name, context=context)
    else:
        return tracer.start_span(name)