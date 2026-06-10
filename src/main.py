import os, sys, time
import asyncio
import importlib.util
import json
import logging 
from datetime import datetime
from urllib.parse import urlencode
import redis
import httpx
# 导入 FastAPI 核心模块
from fastapi import FastAPI,Body, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, Response, StreamingResponse
# 仅保留 Mount 用于组合应用
from starlette.routing import Mount, Route
from pydantic import BaseModel, ValidationError
from typing import Any, Optional
# 导入您自定义的 Nacos 模块
from v2.nacos import NacosNamingService, ClientConfigBuilder, RegisterInstanceParam

# 确保在所有导入之前添加搜索路径
# 获取当前文件的目录（src目录）
current_dir = os.path.dirname(os.path.abspath(__file__))
# 添加 src 目录到搜索路径
sys.path.append(current_dir)

from interview.api.app import app as interview_app
from aicos.api import app as aicos_app

# 导入 dotenv 库来加载 .env 文件中的环境变量
from dotenv import load_dotenv
load_dotenv() 

# 配置基本日志
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

logger.info("Environment variables loaded.")
logger.info("DATABASE_URI: %s", os.getenv("DATABASE_URI"))
logger.info("REDIS_URI: %s", os.getenv("REDIS_URI"))


# --- 1. LangGraph 应用配置 ---
LANGGRAPH_APP_MODULE_PATH = "langgraph_api.server"
LANGGRAPH_APP_VARIABLE = "app"

# --- 2. 动态加载 LangGraph Server 应用 ---
# 目标：获取 LangGraph 原始的 app 实例
langgraph_app = None 
langgraph_imported = False

try:
    logger.info("Attempting to load primary application from %s:%s...", LANGGRAPH_APP_MODULE_PATH, LANGGRAPH_APP_VARIABLE)
    
    spec = importlib.util.find_spec(LANGGRAPH_APP_MODULE_PATH)
    if spec is None:
        raise ImportError(f"Cannot find module: {LANGGRAPH_APP_MODULE_PATH}")

    server_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(server_module)
    
    # 获取 LangGraph 原始的 ASGI 应用实例
    langgraph_app = getattr(server_module, LANGGRAPH_APP_VARIABLE) 
    langgraph_imported = True
    logger.info("Successfully loaded LangGraph Server application instance.")

except Exception as e:
    # 这一块代码必须保留，以确保导入失败时程序退出
    logger.critical("Failed to load LangGraph application.")
    logger.exception("FATAL ERROR: LangGraph App import failed. Details: %s: %s", type(e).__name__, e)
    logger.critical("Cannot proceed with server logic.")
    # 在导入失败时，我们让模块级别抛出错误，以便 Uvicorn 捕获
    raise SystemExit(1)


# --- 3. 自定义数据模型 (Pydantic) ---

class ServiceRegistrationRequest(BaseModel):
    """定义服务注册请求体结构"""
    register_ip: str
    register_port: int

# --- 4. 自定义应用 (FastAPI) 和端点 ---

# 创建 FastAPI 应用实例。它将负责 /mas/* 的所有路由和文档生成。
custom_app_instance = FastAPI(
    title="MAS Custom API", 
    description="为 LangGraph 集成的自定义业务接口",
    version="1.0.0"
)

lite_app = FastAPI(
    title="LangGraph Lite API",
    description="Lightweight thread endpoints",
    version="1.0.0"
)

@custom_app_instance.get("/health", summary="健康检查")
async def health_check_endpoint():
    """为反向代理提供一个快速、无阻塞的健康检查点。"""
    # FastAPI 会自动处理响应
    return {"status": "ok", "service": "Base Server Health Check", "version": "1.0"}


@custom_app_instance.post("/service_register", summary="Nacos服务手动注册")
async def service_register_endpoint(
    # FastAPI 会自动处理 JSON 解析和 Pydantic 验证
    data: ServiceRegistrationRequest
):
    """
    手动触发Nacos服务注册 (使用POST请求，请求体中包含IP和端口)。
    FastAPI 会自动验证请求体结构。
    """
    
    register_ip = data.register_ip
    register_port = data.register_port 
    
    logger.info(f"手动触发Nacos服务注册... IP: {register_ip}, Port: {register_port}")
    
    try:
        # 1. 调用实际的注册函数
        await register_to_nacos(register_ip, register_port)
        
        # 2. 成功响应
        return JSONResponse({
            "status": "success",
            "message": "Nacos服务注册成功",
            "service": "mas_test",
            "ip": register_ip,
            "port": register_port
        }, status_code=200)
        
    except Exception as e:
        # 3. 捕获 Nacos 注册失败等服务器端异常，返回 500
        logger.error(f"Nacos服务注册失败: {e}", exc_info=True)
        return JSONResponse({
            "status": "error",
            "message": f"服务注册失败: {type(e).__name__}: {str(e)}",
            "ip": register_ip, 
            "port": register_port
        }, status_code=500)
def _compact_thread_state_payload(state_payload: Any) -> dict:
    if not isinstance(state_payload, dict):
        return {"values": {"messages": []}, "interrupts": [], "metadata": {}}

    values = state_payload.get("values")
    messages = values.get("messages", []) if isinstance(values, dict) else []
    interrupts = state_payload.get("interrupts", [])
    metadata = state_payload.get("metadata", {}) or {}

    return {
        "values": {
            "messages": messages,
        },
        "interrupts": interrupts,
        "metadata": metadata,
    }


def _compact_thread_meta_payload(thread_payload: Any, thread_id: str) -> dict:
    if not isinstance(thread_payload, dict):
        return {"thread_id": thread_id, "metadata": {}}

    return {
        "thread_id": thread_payload.get("thread_id", thread_id),
        "metadata": thread_payload.get("metadata", {}) or {},
    }


def _api_success(data: Any, msg: str = "ok") -> dict:
    return {"code": 0, "data": data, "msg": msg}


def _api_error(code: int, msg: str, data: Any = None) -> dict:
    return {"code": code, "data": data, "msg": msg}


def _get_remote_graph_base_url() -> str:
    return os.getenv("remote_graph_service") or "http://127.0.0.1:2024"


STATE_SSE_CONTROL_QUERY_PARAMS = {
    "thread_id",
    "poll_interval",
    "heartbeat_interval",
    "chunk_size",
    "message_chunk_size",
}


class UpstreamStateError(Exception):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def _build_upstream_path(
    path: str,
    request: Request,
    excluded_query_params: Optional[set[str]] = None,
) -> str:
    excluded_query_params = excluded_query_params or set()
    query_items = [
        (key, value)
        for key, value in request.query_params.multi_items()
        if key not in excluded_query_params
    ]
    if not query_items:
        return path
    return f"{path}?{urlencode(query_items)}"


def _get_forward_headers(request: Request, accept: str = "application/json") -> dict:
    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in {"host", "content-length", "accept"}
    }
    headers["accept"] = accept
    return headers


def _create_graph_http_client(timeout: float) -> httpx.AsyncClient:
    remote_graph_service = os.getenv("remote_graph_service")
    if remote_graph_service:
        return httpx.AsyncClient(
            base_url=_get_remote_graph_base_url(),
            timeout=timeout,
        )

    transport = httpx.ASGITransport(app=langgraph_app)
    return httpx.AsyncClient(
        transport=transport,
        base_url=_get_remote_graph_base_url(),
        timeout=timeout,
    )


def _extract_upstream_error_message(response: httpx.Response) -> str:
    try:
        payload = response.json()
        if isinstance(payload, dict):
            return payload.get("detail", "") or payload.get("message", "")
    except Exception:
        pass
    return response.text


async def _fetch_thread_state_payload(
    client: httpx.AsyncClient,
    upstream_path: str,
    headers: dict,
) -> Any:
    try:
        response = await client.get(upstream_path, headers=headers)
    except httpx.HTTPError as exc:
        logger.error("Failed to fetch LangGraph thread state: %s", exc, exc_info=True)
        raise UpstreamStateError(502, "Failed to fetch LangGraph thread state") from exc

    if response.status_code >= 400:
        error_message = _extract_upstream_error_message(response)
        raise UpstreamStateError(
            response.status_code,
            error_message or "Upstream request failed",
        )

    try:
        return response.json()
    except ValueError as exc:
        logger.error("LangGraph thread state response is not valid JSON", exc_info=True)
        raise UpstreamStateError(502, "LangGraph thread state response is not valid JSON") from exc


def _json_response_for_upstream_state_error(exc: UpstreamStateError) -> Response:
    return Response(
        content=json.dumps(_api_error(exc.status_code, exc.message), ensure_ascii=False),
        status_code=exc.status_code,
        media_type="application/json",
    )


def _format_sse_event(event: str, data: Any) -> str:
    data_text = json.dumps(data, ensure_ascii=False, default=str)
    lines = [f"event: {event}"]
    lines.extend(f"data: {line}" for line in data_text.splitlines() or [""])
    return "\n".join(lines) + "\n\n"


def _get_float_query_param(
    request: Request,
    name: str,
    default: float,
    minimum: float,
    maximum: float,
) -> float:
    raw_value = request.query_params.get(name)
    if raw_value is None:
        return default
    try:
        value = float(raw_value)
    except ValueError:
        return default
    return min(max(value, minimum), maximum)


def _get_int_query_param(
    request: Request,
    name: str,
    default: int,
    minimum: int,
    maximum: int,
) -> int:
    raw_value = request.query_params.get(name)
    if raw_value is None:
        return default
    try:
        value = int(raw_value)
    except ValueError:
        return default
    return min(max(value, minimum), maximum)


async def get_thread_state_lite_endpoint(thread_id: str, request: Request):
    if not langgraph_imported or langgraph_app is None:
        raise HTTPException(status_code=503, detail="LangGraph application is not available")

    upstream_path = _build_upstream_path(f"/threads/{thread_id}/state", request)
    headers = _get_forward_headers(request)
    async with _create_graph_http_client(timeout=120.0) as client:
        try:
            state_payload = await _fetch_thread_state_payload(client, upstream_path, headers)
        except UpstreamStateError as exc:
            return _json_response_for_upstream_state_error(exc)

    return _api_success(_compact_thread_state_payload(state_payload))


async def stream_thread_state_messages_lite_endpoint(thread_id: str, request: Request):
    if not langgraph_imported or langgraph_app is None:
        raise HTTPException(status_code=503, detail="LangGraph application is not available")

    upstream_path = _build_upstream_path(
        f"/threads/{thread_id}/state",
        request,
        excluded_query_params=STATE_SSE_CONTROL_QUERY_PARAMS,
    )
    headers = _get_forward_headers(request)
    message_chunk_size = _get_int_query_param(
        request,
        request.query_params.get("chunk_size") and "chunk_size" or "message_chunk_size",
        5,
        3,
        5,
    )

    async def event_generator():
        async with _create_graph_http_client(timeout=30.0) as client:
            try:
                state_payload = await _fetch_thread_state_payload(client, upstream_path, headers)
            except UpstreamStateError as exc:
                yield _format_sse_event(
                    "state_error",
                    {
                        "status_code": exc.status_code,
                        "message": exc.message,
                    }
                )
                return

        compact_state = _compact_thread_state_payload(state_payload)
        messages = compact_state["values"]["messages"]
        interrupts = compact_state["interrupts"]
        metadata = compact_state["metadata"]
        total_messages = len(messages)

        if total_messages == 0:
            yield _format_sse_event(
                "messages",
                {"items": [], "offset": 0, "total": 0, "done": True},
            )
        else:
            for offset in range(0, total_messages, message_chunk_size):
                if await request.is_disconnected():
                    break

                end = min(offset + message_chunk_size, total_messages)
                yield _format_sse_event(
                    "messages",
                    {
                        "items": messages[offset:end],
                        "offset": offset,
                        "total": total_messages,
                        "done": end >= total_messages,
                    },
                )
                await asyncio.sleep(0)

        if not await request.is_disconnected():
            yield _format_sse_event("interrupts", interrupts)
            yield _format_sse_event("metadata", metadata)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@lite_app.get(
    "/threads/{thread_id}/state",
    summary="Get compact LangGraph thread state",
)
async def get_thread_state_lite_v2_endpoint(thread_id: str, request: Request):
    return await get_thread_state_lite_endpoint(thread_id, request)


@lite_app.get(
    "/threads/{thread_id}/state/sse",
    summary="Stream compact LangGraph thread state messages",
)
async def stream_thread_state_messages_lite_v2_endpoint(thread_id: str, request: Request):
    return await stream_thread_state_messages_lite_endpoint(thread_id, request)


@lite_app.get(
    "/state/sse",
    summary="Stream compact LangGraph thread state messages",
)
async def stream_thread_state_messages_lite_simple_endpoint(request: Request):
    thread_id = request.query_params.get("thread_id")
    if not thread_id:
        raise HTTPException(status_code=400, detail="thread_id is required")
    return await stream_thread_state_messages_lite_endpoint(thread_id, request)


async def get_thread_meta_lite_endpoint(thread_id: str, request: Request):
    if not langgraph_imported or langgraph_app is None:
        raise HTTPException(status_code=503, detail="LangGraph application is not available")

    upstream_path = f"/threads/{thread_id}"
    if request.url.query:
        upstream_path = f"{upstream_path}?{request.url.query}"

    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in {"host", "content-length"}
    }

    try:
        remote_graph_service = os.getenv("remote_graph_service")
        if remote_graph_service:
            async with httpx.AsyncClient(
                base_url=_get_remote_graph_base_url(),
                timeout=30.0,
            ) as client:
                response = await client.get(upstream_path, headers=headers)
        else:
            transport = httpx.ASGITransport(app=langgraph_app)
            async with httpx.AsyncClient(
                transport=transport,
                base_url=_get_remote_graph_base_url(),
                timeout=30.0,
            ) as client:
                response = await client.get(upstream_path, headers=headers)
    except httpx.HTTPError as exc:
        logger.error("Failed to fetch LangGraph thread metadata: %s", exc, exc_info=True)
        return JSONResponse(
            _api_error(502, "Failed to fetch LangGraph thread metadata"),
            status_code=502,
        )

    if response.status_code >= 400:
        error_message = ""
        try:
            error_message = response.json().get("detail", "")
        except Exception:
            error_message = response.text
        return Response(
            content=json.dumps(_api_error(response.status_code, error_message or "Upstream request failed"), ensure_ascii=False),
            status_code=response.status_code,
            media_type="application/json",
        )

    try:
        thread_payload = response.json()
    except ValueError as exc:
        logger.error("LangGraph thread metadata response is not valid JSON", exc_info=True)
        return JSONResponse(
            _api_error(502, "LangGraph thread metadata response is not valid JSON"),
            status_code=502,
        )

    return _api_success(_compact_thread_meta_payload(thread_payload, thread_id))


@lite_app.get(
    "/threads/{thread_id}/meta",
    summary="Get compact LangGraph thread metadata",
)
async def get_thread_meta_lite_v2_endpoint(thread_id: str, request: Request):
    return await get_thread_meta_lite_endpoint(thread_id, request)



# --- 5. LangGraph 应用路由注入 ---
if langgraph_imported and langgraph_app:
    # LangGraph App 的路由列表
    langgraph_app_routes = langgraph_app.routes 
    
    # 创建新的 Mount 路由：/mas，将 FastAPI 应用挂载到此路径
    injected_route = Mount("/mas", app=custom_app_instance)
    lite_route = Mount("/lite", app=lite_app)

    interview_route = Mount("/interview", app=interview_app)
    aicos_route = Mount("/aicos", app=aicos_app)
    
    # 注入：使用 insert(0, ...) 确保它位于列表最前面，优先级最高
    langgraph_app_routes.insert(0, lite_route)
    langgraph_app_routes.insert(0, injected_route)
    langgraph_app_routes.insert(0, interview_route)
    langgraph_app_routes.insert(0, aicos_route)
    
    # 诊断性检查：验证路由是否被添加
    logger.info("Custom Route Injection Complete using FastAPI.")
    logger.info("The final ASGI object 'langgraph_app' is ready for Uvicorn to run.")
    
# ----------------------------------------------------
import socket
import uuid
class RedisDistributedLock:
    """基于 Redis 的分布式锁"""
    
    def __init__(self, redis_client, lock_key="db_init_lock", timeout=30):
        self.redis = redis_client
        self.lock_key = lock_key
        self.timeout = timeout
        self.lock_value = str(uuid.uuid4())
        self.hostname = socket.gethostname()
        self.pid = os.getpid()
        self.container_id = os.getenv("HOSTNAME", "unknown")
    
    def acquire(self, block=True, block_timeout=60):
        """
        获取分布式锁
        block: 是否阻塞等待
        block_timeout: 阻塞超时时间
        """
        if block:
            # 阻塞模式
            start_time = time.time()
            while time.time() - start_time < block_timeout:
                if self.redis.set(self.lock_key, self.lock_value, 
                                  nx=True, ex=self.timeout):
                    logger.info(f"✅ 容器 {self.container_id} 获取 Redis 锁成功")
                    return True
                time.sleep(1)
            logger.warning(f"⏳ 容器 {self.container_id} 获取 Redis 锁超时")
            return False
        else:
            # 非阻塞模式
            acquired = self.redis.set(self.lock_key, self.lock_value, 
                                      nx=True, ex=self.timeout)
            if acquired:
                logger.info(f"✅ 容器 {self.container_id} 获取 Redis 锁成功")
            return acquired
    
    def release(self):
        """释放锁（使用 Lua 脚本确保原子性）"""
        lua_script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """
        self.redis.eval(lua_script, 1, self.lock_key, self.lock_value)
        logger.info(f"🔓 容器 {self.container_id} 释放 Redis 锁")


class DatabaseInitManagerWithRedis:
    """使用 Redis 的数据库初始化管理器"""
    
    def __init__(self):
        from interview.config import settings
        self.redis_url = settings.REDIS_URL
        self.redis_client = None
        self.container_id = os.getenv("HOSTNAME", "unknown")
    
    def get_redis_client(self):
        """获取 Redis 客户端"""
        if not self.redis_client:
            logger.info(f"🔗 容器 {self.container_id} 连接 Redis 服务器: {self.redis_url}")
            self.redis_client = redis.from_url(self.redis_url, decode_responses=True)
        return self.redis_client
    
    def check_database(self):
        """检查数据库是否已初始化"""
        from interview.database.connection import execute_query
        try:
            result = execute_query(
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'sessions'",
                fetch="one"
            )
            return result and result[0] > 0
        except Exception:
            return False
    
    def init_database(self):
        """执行数据库初始化"""
        logger.info(f"🔧 容器 {self.container_id} 执行数据库初始化...")
        
        try:
            from interview.init_database import init_database as _init_database
            _init_database()
            logger.info(f"✅ 容器 {self.container_id} 数据库初始化完成")
            return True
        except Exception as e:
            logger.error(f"❌ 容器 {self.container_id} 数据库初始化失败: {e}")
            return False
    
    def run(self):
        """
        主逻辑：使用 Redis 分布式锁确保数据库只初始化一次
        """
        # 首先检查数据库是否已初始化
        if self.check_database():
            logger.info(f"✅ 容器 {self.container_id} 检测到数据库已初始化，跳过")
            return True
        
        # 获取 Redis 客户端
        redis_client = self.get_redis_client()
        
        # 尝试获取锁
        lock = RedisDistributedLock(redis_client)
        
        if lock.acquire(block=False):
            try:
                # 双重检查
                if self.check_database():
                    logger.info(f"✅ 容器 {self.container_id} 在获取锁后发现数据库已初始化")
                    return True
                
                # 执行初始化
                return self.init_database()
            finally:
                lock.release()
        else:
            # 获取锁失败，等待其他容器完成初始化
            logger.info(f"⏳ 容器 {self.container_id} 等待其他容器完成数据库初始化...")
            
            max_wait = 60
            for i in range(max_wait):
                if self.check_database():
                    logger.info(f"✅ 容器 {self.container_id} 检测到数据库已初始化 (等待 {i+1} 秒)")
                    return True
                
                if i % 5 == 0:
                    logger.info(f"⏳ 仍在等待数据库初始化... ({i+1}/{max_wait})")
                
                time.sleep(1)
            
            logger.warning(f"⚠️ 容器 {self.container_id} 等待数据库初始化超时")
            return False

try:
    manager = DatabaseInitManagerWithRedis()
    manager.run()
except Exception as e:
    logger.error(f"分布式数据库初始化失败: {e}", exc_info=True)
# ----------------------------------------------------


async def register_to_nacos(register_ip:str,register_port:int):
    """注册服务到 Nacos"""

    server_address = os.getenv("NACOS_SERVER_ADDRESS")
    user_name = os.getenv("NACOS_USER_NAME")
    password = os.getenv("NACOS_PASSWORD")
    namespace_id = os.getenv("NACOS_NAMESPACE_ID")

    logger.info("NACOS_SERVER_ADDRESS: %s", server_address)
    logger.info("NACOS_USER_NAME: %s", user_name)
    # logger.info("NACOS_PASSWORD: %s", password) # 避免打印敏感信息
    logger.info("NACOS_NAMESPACE_ID: %s", namespace_id)
    
    if not all([server_address, user_name, password, namespace_id]):
         raise ValueError("部分 Nacos 环境变量缺失。请检查 NACOS_SERVER_ADDRESS, NACOS_USER_NAME, NACOS_PASSWORD, NACOS_NAMESPACE_ID")

    try:
        # 配置 Nacos,客户端配置（Client Configuration)
        client_config = (ClientConfigBuilder()
                             .server_address(server_address)
                             .username(user_name)
                             .password(password)
                             .namespace_id(namespace_id)
                             .build())

        # 创建命名客户端
        naming_client = await NacosNamingService.create_naming_service(client_config)

        # 注册服务,将当前服务实例注册到 Nacos
        await naming_client.register_instance(
            RegisterInstanceParam(
                service_name="mas_test",
                group_name="ai4s",
                ip=register_ip,
                port=register_port,
            )
        )
        logger.info("✅ 服务注册成功")

    except Exception as e:
        logger.error(f"❌ Nacos 注册失败: {e}", exc_info=True)
        # 重新抛出异常，以便 HTTP 接口捕获
        raise 


if __name__ == "__main__":
    logger.info("--- 独立运行 Nacos 注册测试逻辑 ---")
    try:
        # 使用您提供的 IP 和端口进行测试
        asyncio.run(register_to_nacos("101.52.216.165", 2006))
    except KeyboardInterrupt:
        logger.info("用户中断程序")
    except Exception as e:
        # 如果 Nacos 注册失败，这里会捕获到
        logger.error(f"程序运行失败: {e}")
    logger.info("Nacos 注册测试逻辑执行完毕。")
    # 正常运行时，Uvicorn 会使用 langgraph_app 变量启动服务。
