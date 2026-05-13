"""
缓存模块 - 实现检验数据的内存缓存，加速重复查询
"""
import time
import functools
from typing import Optional, Dict, Any, Callable, TypeVar
from dataclasses import dataclass, field
from threading import Lock
import hashlib
import json

from data_models import TestResultSet

T = TypeVar('T')


@dataclass
class CacheEntry:
    """缓存条目"""
    value: Any
    created_at: float
    ttl: Optional[float] = None
    access_count: int = 0
    last_access: float = 0

    def is_expired(self) -> bool:
        """检查是否过期"""
        if self.ttl is None:
            return False
        return time.time() - self.created_at > self.ttl

    def touch(self) -> None:
        """更新访问时间"""
        self.access_count += 1
        self.last_access = time.time()


class DataCache:
    """数据缓存类（支持 TTL 和 LRU）"""

    _instance = None
    _lock = Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        # 缓存存储
        self._patient_records: Dict[str, CacheEntry] = {}
        self._contradiction_results: Dict[str, CacheEntry] = {}
        self._narrative_cache: Dict[str, CacheEntry] = {}

        # 默认配置
        self.default_ttl: float = 3600  # 默认 TTL 1小时
        self.max_entries: int = 1000  # 最大条目数
        self.enable_stats: bool = True

        # 统计信息
        self.stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
        }

    def _generate_key(self, *args, **kwargs) -> str:
        """生成缓存键"""
        key_data = {
            'args': str(args),
            'kwargs': str(sorted(kwargs.items())),
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_str.encode()).hexdigest()

    def _make_patient_key(self, patient_id: str, test_codes: Optional[list] = None) -> str:
        """生成患者记录缓存键"""
        if test_codes:
            codes_str = ','.join(sorted(test_codes))
            return f"patient:{patient_id}:codes:{codes_str}"
        return f"patient:{patient_id}:all"

    def _make_contradiction_key(self, patient_id: str, config_hash: str = "") -> str:
        """生成矛盾检测结果缓存键"""
        return f"contradiction:{patient_id}:{config_hash}"

    def cache_patient_records(
        self,
        patient_id: str,
        result_set: TestResultSet,
        ttl: Optional[float] = None
    ) -> None:
        """缓存患者检验记录

        Args:
            patient_id: 患者ID
            result_set: 检验结果集
            ttl: 过期时间（秒），None 表示不过期
        """
        key = self._make_patient_key(patient_id)
        entry = CacheEntry(
            value=result_set.model_dump() if isinstance(result_set, TestResultSet) else result_set,
            created_at=time.time(),
            ttl=ttl or self.default_ttl,
        )

        with self._lock:
            # 检查条目数量，必要时清理
            if len(self._patient_records) >= self.max_entries:
                self._evict_oldest(self._patient_records)

            self._patient_records[key] = entry

    def get_patient_records(self, patient_id: str, test_codes: Optional[list] = None) -> Optional[TestResultSet]:
        """获取缓存的患者检验记录

        Args:
            patient_id: 患者ID
            test_codes: 可选的检验项目编码列表

        Returns:
            缓存的检验结果集，如果未命中或已过期返回 None
        """
        key = self._make_patient_key(patient_id, test_codes)

        with self._lock:
            if key not in self._patient_records:
                self._record_miss()
                return None

            entry = self._patient_records[key]

            if entry.is_expired():
                del self._patient_records[key]
                self._record_miss()
                return None

            entry.touch()
            self._record_hit()

            # 转换为 TestResultSet
            try:
                return TestResultSet.from_dict(entry.value)
            except Exception:
                return None

    def cache_contradiction_result(
        self,
        patient_id: str,
        result: Dict[str, Any],
        config_hash: str = "",
        ttl: Optional[float] = None
    ) -> None:
        """缓存矛盾检测结果

        Args:
            patient_id: 患者ID
            result: 矛盾检测结果
            config_hash: 配置哈希（用于区分不同配置的检测结果）
            ttl: 过期时间（秒）
        """
        key = self._make_contradiction_key(patient_id, config_hash)
        entry = CacheEntry(
            value=result,
            created_at=time.time(),
            ttl=ttl or self.default_ttl,
        )

        with self._lock:
            if len(self._contradiction_results) >= self.max_entries:
                self._evict_oldest(self._contradiction_results)

            self._contradiction_results[key] = entry

    def get_contradiction_result(
        self,
        patient_id: str,
        config_hash: str = ""
    ) -> Optional[Dict[str, Any]]:
        """获取缓存的矛盾检测结果

        Args:
            patient_id: 患者ID
            config_hash: 配置哈希

        Returns:
            缓存的矛盾检测结果，如果未命中或已过期返回 None
        """
        key = self._make_contradiction_key(patient_id, config_hash)

        with self._lock:
            if key not in self._contradiction_results:
                self._record_miss()
                return None

            entry = self._contradiction_results[key]

            if entry.is_expired():
                del self._contradiction_results[key]
                self._record_miss()
                return None

            entry.touch()
            self._record_hit()
            return entry.value

    def cache_narrative(
        self,
        key_data: str,
        narrative: str,
        ttl: Optional[float] = None
    ) -> None:
        """缓存叙事生成结果

        Args:
            key_data: 关键数据（用于生成缓存键）
            narrative: 生成的叙事文本
            ttl: 过期时间（秒）
        """
        cache_key = hashlib.md5(key_data.encode()).hexdigest()
        entry = CacheEntry(
            value=narrative,
            created_at=time.time(),
            ttl=ttl or self.default_ttl,
        )

        with self._lock:
            if len(self._narrative_cache) >= self.max_entries:
                self._evict_oldest(self._narrative_cache)

            self._narrative_cache[cache_key] = entry

    def get_narrative(self, key_data: str) -> Optional[str]:
        """获取缓存的叙事文本

        Args:
            key_data: 关键数据

        Returns:
            缓存的叙事文本，如果未命中或已过期返回 None
        """
        cache_key = hashlib.md5(key_data.encode()).hexdigest()

        with self._lock:
            if cache_key not in self._narrative_cache:
                self._record_miss()
                return None

            entry = self._narrative_cache[cache_key]

            if entry.is_expired():
                del self._narrative_cache[cache_key]
                self._record_miss()
                return None

            entry.touch()
            self._record_hit()
            return entry.value

    def _evict_oldest(self, cache_dict: Dict[str, CacheEntry]) -> None:
        """清理最老的缓存条目（LRU）"""
        if not cache_dict:
            return

        # 找出最老的条目（最早的 last_access）
        oldest_key = None
        oldest_time = float('inf')

        for key, entry in cache_dict.items():
            access_time = entry.last_access if entry.last_access > 0 else entry.created_at
            if access_time < oldest_time:
                oldest_time = access_time
                oldest_key = key

        if oldest_key:
            del cache_dict[oldest_key]
            self.stats['evictions'] += 1

    def _record_hit(self) -> None:
        """记录缓存命中"""
        if self.enable_stats:
            self.stats['hits'] += 1

    def _record_miss(self) -> None:
        """记录缓存未命中"""
        if self.enable_stats:
            self.stats['misses'] += 1

    def clear_patient_cache(self) -> int:
        """清理患者记录缓存"""
        count = len(self._patient_records)
        with self._lock:
            self._patient_records.clear()
        return count

    def clear_contradiction_cache(self) -> int:
        """清理矛盾检测结果缓存"""
        count = len(self._contradiction_results)
        with self._lock:
            self._contradiction_results.clear()
        return count

    def clear_narrative_cache(self) -> int:
        """清理叙事缓存"""
        count = len(self._narrative_cache)
        with self._lock:
            self._narrative_cache.clear()
        return count

    def clear_all(self) -> Dict[str, int]:
        """清理所有缓存

        Returns:
            各缓存类型的清理数量
        """
        result = {
            'patient_records': self.clear_patient_cache(),
            'contradiction_results': self.clear_contradiction_cache(),
            'narratives': self.clear_narrative_cache(),
        }
        return result

    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息

        Returns:
            包含命中率、大小等信息的统计字典
        """
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = self.stats['hits'] / total_requests if total_requests > 0 else 0.0

        return {
            'hits': self.stats['hits'],
            'misses': self.stats['misses'],
            'evictions': self.stats['evictions'],
            'hit_rate': hit_rate,
            'cache_sizes': {
                'patient_records': len(self._patient_records),
                'contradiction_results': len(self._contradiction_results),
                'narratives': len(self._narrative_cache),
            },
            'total_entries': (
                len(self._patient_records) +
                len(self._contradiction_results) +
                len(self._narrative_cache)
            ),
            'max_entries': self.max_entries,
            'default_ttl': self.default_ttl,
        }

    def set_ttl(self, ttl: float) -> None:
        """设置默认 TTL

        Args:
            ttl: 过期时间（秒）
        """
        self.default_ttl = ttl

    def set_max_entries(self, max_entries: int) -> None:
        """设置最大条目数

        Args:
            max_entries: 最大条目数
        """
        self.max_entries = max_entries


def get_cache() -> DataCache:
    """获取全局缓存实例"""
    return DataCache()


# 装饰器形式的缓存（用于函数级缓存）
def cached(ttl: Optional[float] = None, cache_dict_name: str = "_narrative_cache"):
    """缓存装饰器

    Args:
        ttl: 过期时间（秒）
        cache_dict_name: 缓存字典属性名

    Example:
        @cached(ttl=3600)
        def generate_narrative(data):
            ...
    """
    def decorator(func: Callable) -> Callable:
        cache_key_prefix = func.__name__

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            cache = get_cache()

            # 生成缓存键
            key_data = f"{cache_key_prefix}:{str(args)}:{str(kwargs)}"
            cache_key = hashlib.md5(key_data.encode()).hexdigest()

            # 尝试从缓存获取
            cache_attr = getattr(cache, cache_dict_name, None)
            if cache_attr:
                with cache._lock:
                    if cache_key in cache_attr:
                        entry = cache_attr[cache_key]
                        if not entry.is_expired():
                            entry.touch()
                            cache._record_hit()
                            return entry.value

            # 执行函数
            result = func(*args, **kwargs)

            # 存入缓存
            if cache_attr is not None:
                entry = CacheEntry(
                    value=result,
                    created_at=time.time(),
                    ttl=ttl,
                )
                with cache._lock:
                    cache_attr[cache_key] = entry

            return result

        return wrapper
    return decorator


# 便捷函数
def clear_all_caches() -> Dict[str, int]:
    """清理所有缓存的便捷函数"""
    return get_cache().clear_all()


def get_cache_stats() -> Dict[str, Any]:
    """获取缓存统计的便捷函数"""
    return get_cache().get_stats()


if __name__ == '__main__':
    # 测试缓存功能
    cache = get_cache()

    print("=== 缓存测试 ===")
    print(f"缓存实例: {cache}")

    # 测试统计
    stats = cache.get_stats()
    print(f"初始统计: {stats}")

    # 测试 TTL 设置
    cache.set_ttl(1800)  # 30分钟
    print(f"设置 TTL 为 1800 秒")

    # 模拟缓存操作
    print("\n执行模拟缓存操作...")
    for i in range(5):
        # 模拟缓存命中
        cache._record_hit()
    for i in range(3):
        # 模拟缓存未命中
        cache._record_miss()

    stats = cache.get_stats()
    print(f"操作后统计: {stats}")
    print(f"命中率: {stats['hit_rate']:.2%}")

    # 测试清理
    clear_result = cache.clear_all()
    print(f"清理结果: {clear_result}")

    print("\n缓存模块测试完成")