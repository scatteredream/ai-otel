"""
命令行接口模块
提供ai-otel命令的实现
"""
import argparse
import sys
from typing import List, Optional
from .config import AppConfig
from .server import run_server

def create_parser() -> argparse.ArgumentParser:
    """
    创建命令行参数解析器
    
    Returns:
        argparse.ArgumentParser: 配置好的参数解析器
    """
    parser = argparse.ArgumentParser(
        prog="ai-otel",
        description="通用API代理服务，使用OpenTelemetry链路追踪包装任何HTTP API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  ai-otel serve                                    # 使用默认配置启动服务
  ai-otel serve --port 8080                       # 在端口8080启动服务
  ai-otel serve --host 127.0.0.1 --port 8080     # 指定主机和端口
  ai-otel serve --target-url http://localhost:11434 --service-name my-proxy
        """
    )
    
    # 添加子命令
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # serve 子命令
    serve_parser = subparsers.add_parser(
        "serve",
        help="启动API代理服务器",
        description="启动API代理服务器，转发请求到目标API并添加OpenTelemetry链路追踪"
    )
    
    # 服务器配置参数
    server_group = serve_parser.add_argument_group("服务器配置")
    server_group.add_argument(
        "--host",
        type=str,
        default=None,
        help="服务器监听地址 (默认: 0.0.0.0)"
    )
    server_group.add_argument(
        "--port", "-p",
        type=int,
        default=None,
        help="服务器监听端口 (默认: 8000)"
    )
    server_group.add_argument(
        "--reload",
        action="store_true",
        default=None,
        help="启用自动重载 (开发模式)"
    )
    server_group.add_argument(
        "--no-reload",
        action="store_false",
        dest="reload",
        help="禁用自动重载 (生产模式)"
    )
    server_group.add_argument(
        "--workers",
        type=int,
        default=None,
        help="工作进程数量 (默认: 1，reload模式下强制为1)"
    )
    
    # API配置参数
    api_group = serve_parser.add_argument_group("API配置")
    api_group.add_argument(
        "--target-url",
        type=str,
        default=None,
        help="目标API的基础URL (默认: http://localhost:11434)"
    )
    api_group.add_argument(
        "--timeout",
        type=int,
        default=None,
        help="请求超时时间，单位秒 (默认: 600)"
    )
    
    # OpenTelemetry配置参数
    otel_group = serve_parser.add_argument_group("OpenTelemetry配置")
    otel_group.add_argument(
        "--service-name",
        type=str,
        default=None,
        help="服务名称，用于链路追踪 (默认: api-proxy)"
    )
    otel_group.add_argument(
        "--otlp-endpoint",
        type=str,
        default=None,
        help="OTLP导出器端点 (默认: http://localhost:4317)"
    )
    
    # 通用参数
    parser.add_argument(
        "--version", "-v",
        action="version",
        version="ai-otel 0.2.0"
    )
    
    return parser

def serve_command(args: argparse.Namespace) -> None:
    """
    执行serve命令
    
    Args:
        args: 解析后的命令行参数
    """
    # 从环境变量创建基础配置
    config = AppConfig.from_env()
    
    # 从命令行参数更新配置
    config = config.update_from_args(
        host=args.host,
        port=args.port,
        reload=args.reload,
        workers=args.workers,
        target_url=args.target_url,
        timeout=args.timeout,
        service_name=args.service_name,
        otlp_endpoint=args.otlp_endpoint
    )
    
    # 打印启动信息
    print(f"Starting API proxy service...")
    print(f"Listening: {config.server.host}:{config.server.port}")
    print(f"Target: {config.api.target_base_url}")
    print(f"OTel service name: {config.telemetry.service_name}")
    print(f"OTLP Endpoint: {config.telemetry.otlp_endpoint}")
    if config.server.reload:
        print("Hot reload: true")
    print("=" * 50)
    
    # 启动服务器
    try:
        run_server(config)
    except KeyboardInterrupt:
        print("\nService Stopped")
        sys.exit(0)
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        sys.exit(1)

def main(argv: Optional[List[str]] = None) -> None:
    """
    主入口函数
    
    Args:
        argv: 命令行参数列表，如果为None则使用sys.argv
    """
    parser = create_parser()
    args = parser.parse_args(argv)
    
    # 如果没有指定命令，显示帮助信息
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # 执行对应的命令
    if args.command == "serve":
        serve_command(args)
    else:
        parser.print_help()
        sys.exit(1)

if __name__ == "__main__":
    main()