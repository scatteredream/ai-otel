# `ai-otel`
这是一个使用FastAPI实现的通用API代理，它可以代理转发请求到任何HTTP API服务，支持流式，集成OpenTelemetry进行链路追踪。该代理可用于包装任何API服务，不仅限于OpenAI API。
## 环境要求

- Python 3.8+
- 目标API服务（默认端口7777，可配置）
- OpenTelemetry收集器（可选，用于收集遥测数据）

## 安装项目
`pip install -e .`

## 使用方式
1. 直接使用main.py `python main.py serve`
2. 使用自定义参数启动 `python main.py serve --host 127.0.0.1 --port 8080 --target-url http://localhost:11434`
3. 使用ai-otel命令启动 `ai-otel serve --host 127.0.0.1 --port 8080 --service-name my-proxy`
安装后使用`ai-otel`命令


## 文件说明
1. `app/config.py`：统一配置管理，支持环境变量和命令行参数
2. `app/server.py`：服务器启动模块，支持reload和workers配置
3. `app/cli.py`：完整的CLI命令行接口
4. `main.py`：增强的主入口，支持argparser参数解析
5. `setup.py`：包安装配置，支持ai-otel命令
6. `.env`: 环境配置。参数优先级顺序为：命令行参数、`.env`配置文件、参数

## 功能特点

- 代理转发所有HTTP请求到目标API服务
- 支持任何类型的API服务，包括但不限于OpenAI API、自定义AI API等
- 集成OpenTelemetry进行链路追踪
- 记录请求和响应的详细信息
- 提供健康检查和API文档
- 可配置的API类型和行为



## 配置选项

在`.env`文件中，您可以配置以下选项：

```bash
# 应用配置
PORT=8000  # 应用监听端口 --port 8000
RELOAD=true # 开发模式，调试源码用，强制单worker --reload 或者 --no-reload
WORKERS=1 # 只有RELOAD=false才可以显式设置WORKERS为1以外的值 --workers 1
# 目标API配置
TARGET_API_BASE_URL=http://localhost:7777  # 目标API服务的基础URL --target-url
REQUEST_TIMEOUT=600  # 请求超时时间（秒） --timeout 600
# OpenTelemetry配置
OTEL_SERVICE_NAME=api-proxy  # 服务名称 --service-name api-proxy
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317  # OTel端点 --otlp-endpoint
OTEL_TRACES_SAMPLER=always_on  # 采样策略
OTEL_TRACES_EXPORTER=otlp  # 导出器类型
```


### 使用API

您可以像使用原始API一样使用此代理，只需将请求发送到代理的端点即可。例如：

#### 对于OpenAI API：

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{
    "model": "gpt-3.5-turbo",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'
```

#### 对于其他API：

```bash
curl -X POST http://localhost:8000/api/endpoint \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{
    "param1": "value1",
    "param2": "value2"
  }'
```

## OpenTelemetry配置

默认情况下，遥测数据将发送到`http://localhost:4317`。您可以通过修改`.env`文件中的`OTEL_EXPORTER_OTLP_ENDPOINT`变量来更改此设置。

要查看遥测数据，您需要运行一个OpenTelemetry收集器。您可以使用Jaeger、Zipkin或其他支持OpenTelemetry的系统。

### 使用Jaeger查看链路追踪

1. 使用Docker启动Jaeger：

```bash
docker run -d --name jaeger \
  -e COLLECTOR_OTLP_ENABLED=true \
  -p 16686:16686 \
  -p 4317:4317 \
  -p 4318:4318 \
  jaegertracing/all-in-one:latest
```

2. 访问Jaeger UI：`http://localhost:16686`


