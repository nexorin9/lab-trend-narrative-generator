"""
系统自检脚本 - 验证系统环境依赖和配置完整性
"""
import sys
import os
import json
from pathlib import Path
from datetime import datetime


def check_python_version():
    """检查 Python 版本"""
    version = sys.version_info
    result = {
        "name": "Python Version",
        "status": "ok" if version.major >= 3 and version.minor >= 8 else "warning",
        "message": f"Python {version.major}.{version.minor}.{version.micro}",
        "details": f"Required: >= 3.8"
    }
    return result


def check_required_packages():
    """检查必需依赖包是否安装"""
    required_packages = [
        "rich", "jinja2", "pandas", "polars", "pydantic",
        "fastapi", "uvicorn", "pyyaml", "pytest"
    ]
    results = []
    all_ok = True

    for package in required_packages:
        try:
            __import__(package)
            results.append({
                "name": package,
                "status": "ok",
                "message": f"{package} is installed"
            })
        except ImportError:
            results.append({
                "name": package,
                "status": "error",
                "message": f"{package} is NOT installed"
            })
            all_ok = False

    return {
        "name": "Required Packages",
        "status": "ok" if all_ok else "error",
        "message": f"{len([r for r in results if r['status'] == 'ok'])}/{len(required_packages)} installed",
        "details": results
    }


def check_api_keys():
    """检查 API key 是否配置"""
    api_keys = {
        "OPENAI_API_KEY": os.environ.get("OPENAI_API_KEY", ""),
        "ANTHROPIC_API_KEY": os.environ.get("ANTHROPIC_API_KEY", "")
    }

    has_any_key = any(key for key in api_keys.values())
    results = []

    for key_name, key_value in api_keys.items():
        if key_value:
            masked = key_value[:8] + "..." if len(key_value) > 8 else "***"
            results.append({
                "name": key_name,
                "status": "ok",
                "message": f"Configured: {masked}"
            })
        else:
            results.append({
                "name": key_name,
                "status": "warning",
                "message": "Not configured (mock mode will be used)"
            })

    return {
        "name": "API Keys",
        "status": "ok" if has_any_key else "warning",
        "message": "Mock mode" if not has_any_key else "At least one key configured",
        "details": results
    }


def check_directories():
    """检查项目目录结构"""
    base_dir = Path(__file__).parent.parent
    required_dirs = ["src", "data", "templates", "static", "tests"]
    results = []
    all_exist = True

    for dir_name in required_dirs:
        dir_path = base_dir / dir_name
        if dir_path.exists():
            results.append({
                "name": dir_name,
                "status": "ok",
                "message": f"Directory exists: {dir_path}"
            })
        else:
            results.append({
                "name": dir_name,
                "status": "error",
                "message": f"Directory missing: {dir_path}"
            })
            all_exist = False

    return {
        "name": "Project Directories",
        "status": "ok" if all_exist else "error",
        "message": f"{len([r for r in results if r['status'] == 'ok'])}/{len(required_dirs)} directories exist",
        "details": results
    }


def check_output_directory():
    """检查输出目录权限"""
    base_dir = Path(__file__).parent.parent
    output_dirs = ["data/batch_reports", "logs"]

    results = []
    all_ok = True

    for dir_path in output_dirs:
        full_path = base_dir / dir_path
        if full_path.exists():
            try:
                test_file = full_path / ".write_test"
                test_file.write_text("test")
                test_file.unlink()
                results.append({
                    "name": dir_path,
                    "status": "ok",
                    "message": f"Directory is writable: {full_path}"
                })
            except Exception as e:
                results.append({
                    "name": dir_path,
                    "status": "warning",
                    "message": f"Directory may not be writable: {e}"
                })
                all_ok = False
        else:
            try:
                full_path.mkdir(parents=True, exist_ok=True)
                results.append({
                    "name": dir_path,
                    "status": "ok",
                    "message": f"Directory created: {full_path}"
                })
            except Exception as e:
                results.append({
                    "name": dir_path,
                    "status": "error",
                    "message": f"Cannot create directory: {e}"
                })
                all_ok = False

    return {
        "name": "Output Directories",
        "status": "ok" if all_ok else "warning",
        "message": "All output directories are accessible",
        "details": results
    }


def check_config_files():
    """检查配置文件完整性"""
    base_dir = Path(__file__).parent.parent
    required_files = ["requirements.txt", "README.md", "pytest.ini"]
    results = []
    all_exist = True

    for file_name in required_files:
        file_path = base_dir / file_name
        if file_path.exists():
            results.append({
                "name": file_name,
                "status": "ok",
                "message": f"File exists: {file_path}"
            })
        else:
            results.append({
                "name": file_name,
                "status": "warning",
                "message": f"File missing: {file_path}"
            })

    return {
        "name": "Config Files",
        "status": "ok",
        "message": f"{len([r for r in results if r['status'] == 'ok'])}/{len(required_files)} config files exist",
        "details": results
    }


def generate_health_report():
    """生成健康报告"""
    checks = [
        check_python_version(),
        check_required_packages(),
        check_api_keys(),
        check_directories(),
        check_output_directory(),
        check_config_files(),
    ]

    overall_status = "ok"
    for check in checks:
        if check["status"] == "error":
            overall_status = "error"
            break
        elif check["status"] == "warning" and overall_status != "error":
            overall_status = "warning"

    report = {
        "timestamp": datetime.now().isoformat(),
        "overall_status": overall_status,
        "checks": checks,
        "summary": {
            "total_checks": len(checks),
            "passed": len([c for c in checks if c["status"] == "ok"]),
            "warnings": len([c for c in checks if c["status"] == "warning"]),
            "errors": len([c for c in checks if c["status"] == "error"]),
        }
    }

    return report


def print_report(report):
    """打印健康报告到控制台"""
    print("=" * 60)
    print("系统健康检查报告")
    print("=" * 60)
    print(f"时间: {report['timestamp']}")
    print(f"总体状态: {report['overall_status'].upper()}")
    print()

    for check in report["checks"]:
        status_icon = {
            "ok": "[✓]",
            "warning": "[!]",
            "error": "[✗]"
        }.get(check["status"], "[?]")

        print(f"{status_icon} {check['name']}: {check['message']}")

        if "details" in check and isinstance(check["details"], list):
            for detail in check["details"]:
                detail_status = detail.get("status", "unknown")
                detail_icon = {
                    "ok": "  ✓",
                    "warning": "  !",
                    "error": "  ✗"
                }.get(detail_status, "  ?")
                print(f"      {detail_icon} {detail.get('message', '')}")

    print()
    print("-" * 60)
    summary = report["summary"]
    print(f"检查总数: {summary['total_checks']}")
    print(f"通过: {summary['passed']}")
    print(f"警告: {summary['warnings']}")
    print(f"错误: {summary['errors']}")
    print("=" * 60)


def save_report(report, output_path=None):
    """保存报告到 JSON 文件"""
    if output_path is None:
        base_dir = Path(__file__).parent.parent
        output_path = base_dir / "data" / "health_report.json"

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"健康报告已保存到: {output_path}")


if __name__ == "__main__":
    report = generate_health_report()
    print_report(report)

    # 保存报告
    save_path = None
    if len(sys.argv) > 1:
        save_path = sys.argv[1]
    save_report(report, save_path)

    # 根据总体状态退出
    if report["overall_status"] == "error":
        sys.exit(1)
    elif report["overall_status"] == "warning":
        sys.exit(0)  # 警告不视为失败
    else:
        sys.exit(0)