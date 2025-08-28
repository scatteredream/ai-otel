"""
通用API代理路由和逻辑模块
"""
import os
import json
from typing import Any, Dict, Optional, AsyncGenerator
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import StreamingResponse
import httpx
from opentelemetry import trace
from .telemetry import create_span
from dotenv import load_dotenv


# 创建API路由器
router = APIRouter()

# 导入配置模块
from .config import get_config

# 获取tracer
tracer = trace.get_tracer(__name__)

def is_streaming_request(request_body: bytes, headers: dict) -> bool:
    """
    检测是否为流式请求
    
    Args:
        request_body: 请求体
        headers: 请求头
        
    Returns:
        bool: 是否为流式请求
    """
    # 检查Accept头是否包含text/event-stream
    accept_header = headers.get("accept", "")
    if "text/event-stream" in accept_header:
        return True
    
    # 检查请求体中是否包含stream=true
    try:
        if request_body:
            json_body = json.loads(request_body)
            return json_body.get("stream", False)
    except (json.JSONDecodeError, TypeError):
        pass
    
    return False

async def stream_response(
    method: str,
    url: str,
    headers: dict,
    content: bytes,
    span: Any,
    timeout: int = None
) -> AsyncGenerator[bytes, None]:
    """
    流式响应生成器
    
    Args:
        method: HTTP方法
        url: 请求URL
        headers: 请求头
        content: 请求体
        span: OpenTelemetry span
        timeout: 请求超时时间
        
    Yields:
        bytes: 响应数据块
    """
    # 获取配置
    if timeout is None:
        config = get_config()
        timeout = config.api.request_timeout
    
    # 在生成器内部创建和管理httpx客户端
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            async with client.stream(
                method=method,
                url=url,
                headers=headers,
                content=content,
            ) as response:
                # 记录响应状态码
                span.set_attribute("http.status_code", response.status_code)
                span.set_attribute("streaming", True)
                
                # 如果响应状态码不是2xx，读取完整错误响应
                if response.status_code >= 400:
                    error_content = await response.aread()
                    span.set_attribute("error", True)
                    span.set_attribute("error.status_code", response.status_code)
                    yield error_content
                    return
                
                # 流式转发响应数据
                bytes_transferred = 0
                chunk_count = 0
                first_chunk_time = None
                
                async for chunk in response.aiter_bytes():
                    if chunk:
                        chunk_count += 1
                        bytes_transferred += len(chunk)
                        
                        # 只记录第一块数据的信息
                        if chunk_count == 1:
                            import time
                            first_chunk_time = time.time()
                            span.set_attribute("streaming.first_chunk_size", len(chunk))
                            span.set_attribute("streaming.first_chunk_time", first_chunk_time)
                        
                        yield chunk
                
                # 记录最后一块数据的信息
                if chunk_count > 0:
                    import time
                    last_chunk_time = time.time()
                    span.set_attribute("streaming.total_chunks", chunk_count)
                    span.set_attribute("streaming.last_chunk_time", last_chunk_time)
                    if first_chunk_time:
                        span.set_attribute("streaming.duration_seconds", last_chunk_time - first_chunk_time)
                
                # 记录传输的字节数
                span.set_attribute("http.response_content_length", bytes_transferred)
                
        except httpx.RequestError as e:
            # 记录错误
            span.record_exception(e)
            span.set_attribute("error", True)
            span.set_attribute("error.message", str(e))
            
            # 返回错误响应
            error_response = {
                "error": {
                    "message": f"Error forwarding request: {str(e)}",
                    "type": "request_error"
                }
            }
            yield json.dumps(error_response).encode()

async def forward_request(
    request: Request,
    path: str,
    timeout: int = None,
) -> Response:
    """
    转发请求到目标API服务
    
    Args:
        request: FastAPI请求对象
        path: API路径
        timeout: 请求超时时间（秒）
        
    Returns:
        Response: API响应
    """
    # 获取配置
    config = get_config()
    if timeout is None:
        timeout = config.api.request_timeout
    
    # 创建span - 使用实际的HTTP方法和路径作为操作名称
    operation_name = f"{request.method} {path}"
    with tracer.start_as_current_span(operation_name) as span:
        # 记录请求路径
        span.set_attribute("http.path", path)
        span.set_attribute("http.method", request.method)
        
        # 获取请求头
        headers = dict(request.headers)
        content_type = headers.get("content-type", "application/json")
        
        # 获取请求体
        body = await request.body()
        
        # 检测是否为流式请求
        is_streaming = is_streaming_request(body, headers)
        span.set_attribute("is_streaming", is_streaming)
        
        # 如果有请求体且是JSON格式，记录请求参数
        if body and content_type == "application/json":
            try:
                json_body = json.loads(body)
                
                # 根据API类型记录特定信息
                # 记录模型名称
                if "model" in json_body:
                    span.set_attribute("api.model", json_body["model"])
                # 记录请求类型（如果是聊天请求）
                if path.endswith("/chat/completions"):
                    span.set_attribute("api.request_type", "chat")
                elif path.endswith("/completions"):
                    span.set_attribute("api.request_type", "completion")
                
                # 记录请求体大小
                span.set_attribute("http.request_content_length", len(body))
            except json.JSONDecodeError:
                pass
        
        # 构建目标URL
        url = f"{config.api.target_base_url}{path}"
        span.set_attribute("http.url", url)
        
        # 如果是流式请求，使用StreamingResponse
        if is_streaming:
            return StreamingResponse(
                stream_response(request.method, url, headers, body, span, timeout),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "*",
                    "Access-Control-Allow-Methods": "*",
                }
            )
        
        # 非流式请求，使用原有逻辑
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                # 发送请求到目标API
                response = await client.request(
                    method=request.method,
                    url=url,
                    headers=headers,
                    content=body,
                )
                
                # 记录响应状态码
                span.set_attribute("http.status_code", response.status_code)
                span.set_attribute("http.response_content_length", len(response.content))
                
                # 返回响应
                return Response(
                    content=response.content,
                    status_code=response.status_code,
                    headers=dict(response.headers),
                )
            except httpx.RequestError as e:
                # 记录错误
                span.record_exception(e)
                span.set_attribute("error", True)
                span.set_attribute("error.message", str(e))
                
                # 抛出HTTP异常
                raise HTTPException(
                    status_code=500,
                    detail=f"Error forwarding request: {str(e)}",
                )

# 通用路由，转发所有API请求
@router.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
async def api_request_proxy(request: Request, path: str):
    """
    捕获所有API请求并转发
    
    Args:
        request: FastAPI请求对象
        path: API路径
        
    Returns:
        Response: API响应
    """
    # 构建实际的操作名称，格式为 "METHOD /path"
    operation_name = f"{request.method} /{path}"
    
    with tracer.start_as_current_span(operation_name) as span:
        span.set_attribute("http.path", f"/{path}")
        span.set_attribute("http.method", request.method)
        return await forward_request(request, f"/{path}")

# 以下是特定路由，如果openai api，这些路由会被使用
# 保留这些路由是为了兼容性和更好的遥测数据

@router.post("/v1/chat/completions")
async def chat_completions(request: Request):
    """
    聊天补全API
    
    Args:
        request: FastAPI请求对象
        
    Returns:
        Response: API响应
    """
    with tracer.start_as_current_span("POST /v1/chat/completions") as span:
        return await forward_request(request, "/v1/chat/completions")

@router.post("/v1/completions")
async def completions(request: Request):
    """
    文本补全API
    
    Args:
        request: FastAPI请求对象
        
    Returns:
        Response: API响应
    """
    with tracer.start_as_current_span("POST /v1/completions") as span:
        return await forward_request(request, "/v1/completions")

@router.post("/v1/embeddings")
async def embeddings(request: Request):
    """
    嵌入API
    
    Args:
        request: FastAPI请求对象
        
    Returns:
        Response: API响应
    """
    with tracer.start_as_current_span("POST /v1/embeddings") as span:
        return await forward_request(request, "/v1/embeddings")

@router.get("/v1/models")
async def list_models(request: Request):
    """
    列出模型API
    
    Args:
        request: FastAPI请求对象
        
    Returns:
        Response: API响应
    """
    with tracer.start_as_current_span("GET /v1/models") as span:
        return await forward_request(request, "/v1/models")