"""
服务器启动模块
负责创建和配置FastAPI应用，以及启动服务器
"""
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import router as api_router
from .telemetry import setup_telemetry
from .config import AppConfig, get_config, set_config

def create_app(config: AppConfig = None) -> FastAPI:
    """
    创建FastAPI应用实例
    
    Args:
        config: 应用配置，如果为None则使用默认配置
        
    Returns:
        FastAPI: 配置好的FastAPI应用实例
    """
    if config is None:
        config = get_config()
    else:
        set_config(config)
    
    # 创建应用标题和描述
    app_title = "通用API代理"
    app_description = "使用OpenTelemetry链路追踪包装任何HTTP API"
    
    # 创建FastAPI应用
    app = FastAPI(
        title=app_title,
        description=app_description,
        version="0.2.0",
    )
    
    # 添加CORS中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 允许所有来源，生产环境中应该限制
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 设置OpenTelemetry
    setup_telemetry(app, service_name=config.telemetry.service_name)
    
    # 包含API路由
    app.include_router(api_router)
    
    @app.get("/")
    async def root():
        """
        根路由，返回API信息
        """
        return {
            "message": f"{app_title}，使用OpenTelemetry链路追踪",
            "target_api": config.api.target_base_url,
            "docs_url": "/docs",
        }
    
    @app.get("/health")
    async def health_check():
        """
        健康检查端点
        """
        return {"status": "healthy"}
    
    return app

def run_server(config: AppConfig = None) -> None:
    """
    启动服务器
    
    Args:
        config: 应用配置，如果为None则使用默认配置
    """
    if config is None:
        config = get_config()
    
    # 设置全局配置，以便create_app工厂函数可以访问
    set_config(config)
    
    # 启动服务器，使用模块路径以支持reload和workers
    if config.server.reload or config.server.workers > 1:
        uvicorn.run(
            "app.server:create_app",
            host=config.server.host,
            port=config.server.port,
            reload=config.server.reload,
            workers=config.server.workers if not config.server.reload else 1,
            factory=True,  # 使用工厂模式
        )
    else:
        # 对于简单情况，直接使用app对象
        app = create_app(config)
        uvicorn.run(
            app,
            host=config.server.host,
            port=config.server.port,
        )

def run_server_from_module(config: AppConfig = None) -> None:
    """
    从模块启动服务器（用于uvicorn命令行）
    
    Args:
        config: 应用配置，如果为None则使用默认配置
    """
    if config is None:
        config = get_config()
    
    # 启动服务器，使用模块路径
    uvicorn.run(
        "app.server:create_app",
        host=config.server.host,
        port=config.server.port,
        reload=config.server.reload,
        workers=config.server.workers if not config.server.reload else 1,
        factory=True,  # 使用工厂模式
    )