"""
自定义异常类定义
用于统一项目内的错误处理
"""


class LabTrendNarrativeError(Exception):
    """项目基础异常类"""

    def __init__(self, message: str = "", detail: str = ""):
        super().__init__(message)
        self.message = message
        self.detail = detail

    def __str__(self):
        if self.detail:
            return f"{self.message}: {self.detail}"
        return self.message


class DataImportError(LabTrendNarrativeError):
    """数据导入错误"""

    def __init__(self, message: str = "数据导入失败", detail: str = ""):
        super().__init__(message, detail)


class ContradictionDetectionError(LabTrendNarrativeError):
    """矛盾检测错误"""

    def __init__(self, message: str = "矛盾检测失败", detail: str = ""):
        super().__init__(message, detail)


class TrendAnalysisError(LabTrendNarrativeError):
    """趋势分析错误"""

    def __init__(self, message: str = "趋势分析失败", detail: str = ""):
        super().__init__(message, detail)


class NarrativeGenerationError(LabTrendNarrativeError):
    """叙事生成错误"""

    def __init__(self, message: str = "叙事生成失败", detail: str = ""):
        super().__init__(message, detail)


class ReportGenerationError(LabTrendNarrativeError):
    """报告生成错误"""

    def __init__(self, message: str = "报告生成失败", detail: str = ""):
        super().__init__(message, detail)


class ValidationError(LabTrendNarrativeError):
    """数据验证错误"""

    def __init__(self, message: str = "数据验证失败", detail: str = ""):
        super().__init__(message, detail)


class ConfigurationError(LabTrendNarrativeError):
    """配置错误"""

    def __init__(self, message: str = "配置错误", detail: str = ""):
        super().__init__(message, detail)


class CacheError(LabTrendNarrativeError):
    """缓存错误"""

    def __init__(self, message: str = "缓存操作失败", detail: str = ""):
        super().__init__(message, detail)


def format_exception(exc: Exception) -> dict:
    """格式化异常为字典，便于日志和API返回"""
    return {
        "type": exc.__class__.__name__,
        "message": str(exc),
        "detail": getattr(exc, "detail", "")
    }


def handle_exception(exc: Exception, logger=None) -> dict:
    """统一异常处理，返回格式化错误信息"""
    error_info = format_exception(exc)
    if logger:
        logger.error(f"{error_info['type']}: {error_info['message']}")
    return error_info