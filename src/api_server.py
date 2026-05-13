"""
API 服务器 - FastAPI REST API
"""
import os
import sys
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.responses import FileResponse

# 添加 src 目录到 sys.path（与 cli.py 保持一致）
src_path = Path(__file__).parent
sys.path.insert(0, str(src_path))

from data_models import TestResultSet
from data_importer import CSVImporter
from contradiction_engine import ContradictionEngine, Contradiction
from trend_analyzer import TrendAnalyzer, TrendSummary
from report_generator import ReportGenerator
from narrative_generator import NarrativeGenerator
from exceptions import (
    DataImportError,
    ContradictionDetectionError,
    TrendAnalysisError,
    NarrativeGenerationError,
    ReportGenerationError,
    handle_exception,
    format_exception,
)
from cache import get_cache, clear_all_caches, get_cache_stats


# Pydantic 模型
class ContradictionResponse(BaseModel):
    """矛盾点响应"""
    patient_id: str
    count: int
    contradictions: List[dict]


class TrendResponse(BaseModel):
    """趋势摘要响应"""
    patient_id: str
    count: int
    trends: List[dict]


class BatchRequest(BaseModel):
    """批量处理请求"""
    csv_path: str
    output_dir: Optional[str] = "data/batch_reports"


class BatchResponse(BaseModel):
    """批量处理响应"""
    status: str
    report_paths: List[str]
    total_processed: int


# 初始化 FastAPI 应用
app = FastAPI(
    title="检验报告矛盾追踪与趋势叙事生成器 API",
    description="提供检验矛盾检测、趋势分析和报告生成接口",
    version="1.0.0"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局组件
importer = CSVImporter()
narrative_generator = NarrativeGenerator()

# 获取项目根目录
project_root = Path(__file__).parent.parent


def get_patient_data(patient_id: str) -> TestResultSet:
    """从数据文件中加载患者数据"""
    data_dir = project_root / "lab-trend-narrative-generator" / "data"

    # 查找匹配的患者数据文件
    csv_files = list(data_dir.glob("*.csv"))
    for csv_file in csv_files:
        try:
            result_sets = importer.import_file(str(csv_file))
            for rs in result_sets:
                if rs.patient_id == patient_id:
                    return rs
        except Exception:
            continue

    raise HTTPException(status_code=404, detail=f"未找到患者 {patient_id} 的数据")


@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "lab-trend-narrative-generator-api"
    }


@app.get("/api/patient/{patient_id}/contradictions", response_model=ContradictionResponse)
async def get_patient_contradictions(patient_id: str):
    """
    获取患者的矛盾报告

    Args:
        patient_id: 患者ID

    Returns:
        ContradictionResponse: 矛盾点列表
    """
    try:
        # 加载患者数据
        result_set = get_patient_data(patient_id)

        # 检测矛盾
        engine = ContradictionEngine()
        contradictions = engine.detect_all(result_set)

        # 生成叙事
        narrative_result = narrative_generator.generate_contradiction_narrative(contradictions)

        return ContradictionResponse(
            patient_id=patient_id,
            count=len(contradictions),
            contradictions=[
                {
                    **c.to_dict(),
                    "narrative": narrative_result.content if narrative_result.success else ""
                }
                for c in contradictions
            ]
        )

    except HTTPException:
        raise
    except DataImportError as e:
        raise HTTPException(status_code=400, detail=format_exception(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=format_exception(e))


@app.get("/api/patient/{patient_id}/trends", response_model=TrendResponse)
async def get_patient_trends(patient_id: str):
    """
    获取患者的趋势摘要

    Args:
        patient_id: 患者ID

    Returns:
        TrendResponse: 趋势摘要列表
    """
    try:
        # 加载患者数据
        result_set = get_patient_data(patient_id)

        # 分析趋势
        analyzer = TrendAnalyzer()
        trends = analyzer.analyze_all(result_set)

        return TrendResponse(
            patient_id=patient_id,
            count=len(trends),
            trends=[
                {
                    "test_code": t.test_code,
                    "test_name": t.test_name,
                    "direction": t.direction.value,
                    "change_rate": round(t.change_rate, 2),
                    "record_count": t.record_count,
                    "description": t.description,
                    "inflexion_points": [
                        {
                            "time": p.time.isoformat(),
                            "value": p.value
                        }
                        for p in t.inflexion_points
                    ]
                }
                for t in trends
            ]
        )

    except HTTPException:
        raise
    except DataImportError as e:
        raise HTTPException(status_code=400, detail=format_exception(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=format_exception(e))


@app.get("/api/patient/{patient_id}/report")
async def get_patient_report(patient_id: str):
    """
    获取患者的完整 HTML 报告

    Args:
        patient_id: 患者ID

    Returns:
        HTML 报告内容
    """
    try:
        # 加载患者数据
        result_set = get_patient_data(patient_id)

        # 检测矛盾
        engine = ContradictionEngine()
        contradictions = engine.detect_all(result_set)

        # 分析趋势
        analyzer = TrendAnalyzer()
        trends = analyzer.analyze_all(result_set)

        # 生成叙事
        contradiction_narrative = narrative_generator.generate_contradiction_narrative(contradictions)
        trend_narrative = narrative_generator.generate_trend_narrative(trends[0]) if trends else None

        # 生成报告
        generator = ReportGenerator()
        html_content = generator.generate_html_report(
            result_set=result_set,
            contradictions=contradictions,
            trend_summaries=trends,
            narrative=contradiction_narrative.content if contradiction_narrative.success else None,
            trend_narrative=trend_narrative.content if trend_narrative and trend_narrative.success else None,
        )

        return {
            "patient_id": patient_id,
            "report": html_content,
            "contradiction_count": len(contradictions),
            "trend_count": len(trends)
        }

    except HTTPException:
        raise
    except DataImportError as e:
        raise HTTPException(status_code=400, detail=format_exception(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=format_exception(e))


@app.post("/api/batch/report", response_model=BatchResponse)
async def batch_report(
    background_tasks: BackgroundTasks,
    csv_file: UploadFile = File(...),
    output_dir: str = Query(default="data/batch_reports")
):
    """
    批量处理 CSV 文件，生成报告

    Args:
        background_tasks: FastAPI 后台任务
        csv_file: 上传的 CSV 文件
        output_dir: 输出目录

    Returns:
        BatchResponse: 批量处理结果
    """
    try:
        # 保存上传的文件
        data_dir = project_root / "lab-trend-narrative-generator" / "data"
        data_dir.mkdir(exist_ok=True)

        temp_csv_path = data_dir / f"temp_{datetime.now().strftime('%Y%m%d%H%M%S')}_{csv_file.filename}"
        with open(temp_csv_path, "wb") as f:
            content = await csv_file.read()
            f.write(content)

        # 创建输出目录
        output_path = project_root / "lab-trend-narrative-generator" / output_dir
        output_path.mkdir(parents=True, exist_ok=True)

        # 处理文件
        report_path = output_path / f"report_{csv_file.filename.replace('.csv', '.html')}"

        # 生成报告
        from report_generator import generate_report_from_files
        generate_report_from_files(
            csv_path=str(temp_csv_path),
            output_path=str(report_path)
        )

        # 删除临时文件
        temp_csv_path.unlink(missing_ok=True)

        return BatchResponse(
            status="success",
            report_paths=[str(report_path)],
            total_processed=1
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量处理失败: {str(e)}")


@app.get("/api/patients")
async def list_patients():
    """
    列出所有已导入的患者ID

    Returns:
        患者ID列表
    """
    try:
        data_dir = project_root / "lab-trend-narrative-generator" / "data"
        csv_files = list(data_dir.glob("*.csv"))

        patient_ids = set()
        for csv_file in csv_files:
            if csv_file.name.startswith("temp_"):
                continue
            try:
                result_sets = importer.import_file(str(csv_file))
                for rs in result_sets:
                    patient_ids.add(rs.patient_id)
            except Exception:
                continue

        return {
            "count": len(patient_ids),
            "patient_ids": sorted(list(patient_ids))
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取患者列表失败: {str(e)}")


@app.get("/api/cache/stats")
async def get_cache_statistics():
    """
    获取缓存统计信息

    Returns:
        缓存命中率、大小等信息
    """
    try:
        stats = get_cache_stats()
        return {
            "status": "ok",
            "stats": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取缓存统计失败: {str(e)}")


@app.post("/api/cache/clear")
async def clear_cache():
    """
    清理所有缓存

    Returns:
        清理结果
    """
    try:
        result = clear_all_caches()
        return {
            "status": "ok",
            "cleared": result,
            "message": "所有缓存已清理"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清理缓存失败: {str(e)}")


@app.get("/api/cache/patient/{patient_id}", response_model=ContradictionResponse)
async def get_cached_patient_data(patient_id: str):
    """
    获取缓存的患者检验记录和矛盾检测结果

    Args:
        patient_id: 患者ID

    Returns:
        缓存数据
    """
    try:
        cache = get_cache()

        # 尝试从缓存获取患者记录
        cached_data = cache.get_patient_records(patient_id)
        if cached_data:
            # 缓存命中，返回缓存的矛盾检测结果
            cached_result = cache.get_contradiction_result(patient_id)
            if cached_result:
                return ContradictionResponse(
                    patient_id=patient_id,
                    count=len(cached_result.get('contradictions', [])),
                    contradictions=cached_result.get('contradictions', [])
                )

        # 缓存未命中，从数据文件加载
        result_set = get_patient_data(patient_id)

        # 缓存患者记录
        cache.cache_patient_records(patient_id, result_set)

        # 检测矛盾
        engine = ContradictionEngine()
        contradictions = engine.detect_all(result_set)

        # 缓存矛盾检测结果
        cache.cache_contradiction_result(
            patient_id,
            {'contradictions': [c.to_dict() for c in contradictions]}
        )

        return ContradictionResponse(
            patient_id=patient_id,
            count=len(contradictions),
            contradictions=[c.to_dict() for c in contradictions]
        )

    except HTTPException:
        raise
    except DataImportError as e:
        raise HTTPException(status_code=400, detail=format_exception(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=format_exception(e))


if __name__ == "__main__":
    import uvicorn

    # 获取端口（默认 8000）
    port = int(os.environ.get("PORT", "8000"))

    print(f"启动 API 服务器: http://0.0.0.0:{port}")
    print(f"API 文档: http://0.0.0.0:{port}/docs")
    print(f"健康检查: http://0.0.0.0:{port}/health")

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        reload=False
    )