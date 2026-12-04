"""Provider-specific request options; no credentials, retries, or logging."""

# Only server-defined messages may reach the UI. Never reflect upstream error
# bodies, which can contain credentials or the user's complete prompt.
PROVIDER_ERRORS = {
    'provider_connection': '模型连接失败或中途断开；未发布未完成答文，未自动重试。',
    'provider_read_timeout': '模型服务响应超时；未发布未完成答文，未自动重试。',
    'provider_authentication': '模型服务凭证无效或已过期（HTTP 401），请在设置中检查接口配置。',
    'provider_payment_required': '模型服务余额不足或计费受限（HTTP 402），请在服务商控制台检查余额；未自动重试。',
    'provider_permission': '模型服务权限不足（HTTP 403），请检查该接口和模型的访问权限。',
    'provider_rate_limit': '模型服务请求受限（HTTP 429），请稍后手动重试；当前没有自动重试。',
    'provider_unavailable': '模型服务暂不可用，请稍后手动重试；未发布未完成答文。',
}


def provider_error_event(status):
    code = {401: 'provider_authentication', 402: 'provider_payment_required',
            403: 'provider_permission', 429: 'provider_rate_limit'}.get(status)
    if status in (500, 502, 503, 504):
        code = 'provider_unavailable'
    return {'error_code': code or 'provider_error',
            'error': PROVIDER_ERRORS.get(code, f'模型服务请求失败（HTTP {status}）')}


def connection_error_event(exc):
    import httpx
    code = ('provider_read_timeout' if isinstance(exc,httpx.TimeoutException) else
            'provider_connection' if isinstance(exc,httpx.TransportError) else None)
    return {'error_code':code, 'error':PROVIDER_ERRORS.get(code,'模型连接暂不可用，请检查服务配置后重试')}


def openai_payload(cfg, messages, max_tokens, *, stream=False):
    payload = {"model": cfg["model"], "max_tokens": max_tokens, "messages": messages, "stream": stream}
    if cfg.get("provider") == "deepseek":
        # Explicit role-specific thinking; ordinary translation stays non-thinking.
        # https://api-docs.deepseek.com/guides/thinking_mode/
        payload["thinking"] = {"type": "enabled" if cfg.get("agent_reasoning") else "disabled"}
        if cfg.get("agent_reasoning"):
            payload["reasoning_effort"] = "high"
        if stream:
            payload["stream_options"] = {"include_usage": True}
    if cfg.get("structured_evidence"):
        payload["response_format"] = {"type": "json_object"}
    return payload


def report_usage(cfg, data):
    """An in-process evaluation observer receives numbers, never request headers."""
    observer = cfg.get("usage_observer")
    if not callable(observer) or not isinstance(data, dict):
        return
    usage = data.get("usage")
    if isinstance(usage, dict):
        observer({key: value for key, value in usage.items()
                  if key in ("prompt_tokens", "completion_tokens", "total_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens")
                  and type(value) is int and value >= 0})


def transport_failure_metadata(error):
    """Diagnose transport failures without recording messages or addresses.

    httpx and httpcore both wrap the OS error as ConnectError; retaining only
    those first two names hid whether a real run failed in DNS, TCP or TLS.
    Whitelisted types/numeric codes only; never serialize exception arguments.
    """
    chain, seen, current = [], set(), error
    while isinstance(current, BaseException) and id(current) not in seen and len(chain) < 8:
        seen.add(id(current))
        item = {'type': type(current).__name__}
        for field in ('errno', 'winerror'):
            value = getattr(current, field, None)
            if type(value) is int:
                item[field] = value
        chain.append(item)
        current = current.__cause__ or current.__context__
    return {'error_type': type(error).__name__,
            'cause_type': type(error.__cause__).__name__ if error.__cause__ else None,
            'error_chain': chain}
