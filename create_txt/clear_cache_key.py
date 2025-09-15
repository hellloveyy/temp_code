import redis


def get_redis_connection():
    """
    获取异步 Redis 连接
    
    Returns:
        redis.Redis: 异步 Redis 连接实例
    """
    return redis.Redis(
        host="r-2zeohh3prbxi0ruxi4.redis.rds.aliyuncs.com",
        port=6379,
        db=1,
        username="r-2zeohh3prbxi0ruxi4",
        password="",
        # 添加超时设置，防止连接卡死
        socket_connect_timeout=5,   # 连接超时：5秒
        socket_timeout=5,           # 读写超时：5秒
        # 注意：redis-py 6.0+ 中 retry_on_timeout 已弃用
        # retry_on_timeout=True,    # 移除这行
        health_check_interval=30,   # 健康检查间隔：30秒
        decode_responses=True       # 自动解码响应
    )


def clear_key(key: str) -> bool:
    """
    删除指定的 Redis key
    
    Args:
        key: 要删除的 Redis key
        
    Returns:
        bool: 删除是否成功
    """
    redis_client = get_redis_connection()
    try:
        return bool(redis_client.delete(key))
    finally:
        redis_client.close()


if __name__ == "__main__":
    clear_key("b05bf73355f4d438f6ec824fc13ddefe")
