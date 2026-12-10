import hashlib
import json
from redis import Redis
from app.core.config import get_settings

def connection():
    return Redis.from_url(get_settings().redis_url,socket_timeout=2,socket_connect_timeout=2)

def admit(client,scope,limit=10):
    key="factforge:evidence:limit:"+hashlib.sha256(scope.encode()).hexdigest()
    return int(client.eval("local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],60) end; return n",1,key))<=limit

def cached_discovery(client,claim,providers,discover):
    key="factforge:evidence:search:"+hashlib.sha256(json.dumps([claim,[p.name for p in providers]]).encode()).hexdigest()
    try:
        value=client.get(key)
        if value:
            return json.loads(value)
    except Exception:
        pass
    result=discover(claim,providers)
    if result["status"]=="ok":
        try:
            client.setex(key,300,json.dumps(result))
        except Exception:
            pass
    return result
