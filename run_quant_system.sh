#!/bin/bash
# 标普500量化交易系统启动脚本

echo "🚀 启动标普500量化交易系统"
echo "================================"

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到Python3，请先安装Python3"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv_quant" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv_quant
fi

# 激活虚拟环境
source venv_quant/bin/activate

# 检查依赖
echo "🔍 检查依赖包..."
REQUIRED_PACKAGES=("pandas" "numpy" "yfinance")
for package in "${REQUIRED_PACKAGES[@]}"; do
    if ! python3 -c "import $package" 2>/dev/null; then
        echo "📥 安装 $package..."
        pip install $package --quiet
    fi
done

echo "✅ 环境准备完成"

# 显示菜单
echo ""
echo "📋 请选择操作:"
echo "   1. 运行完整回测 (2024年)"
echo "   2. 运行快速测试"
echo "   3. 启动实时监控"
echo "   4. 查看系统指南"
echo "   5. 退出"
echo ""

read -p "请输入选项 (1-5): " choice

case $choice in
    1)
        echo "🔍 运行完整回测..."
        python3 -c "
import sys
sys.path.append('.')
from sp500_quant_system import SP500QuantSystem
system = SP500QuantSystem()
results = system.run_backtest('2024-01-01', '2024-12-31')
report = system.generate_report(results['results'])
print(report)
"
        ;;
    2)
        echo "🧪 运行快速测试..."
        python3 test_quant_simple.py
        ;;
    3)
        echo "📡 启动实时监控 (每24小时运行一次)..."
        echo "按 Ctrl+C 停止监控"
        python3 -c "
import sys
sys.path.append('.')
from sp500_quant_system import SP500QuantSystem
system = SP500QuantSystem()
system.run_live_monitoring(interval_hours=24)
"
        ;;
    4)
        echo "📚 打开系统指南..."
        if command -v less &> /dev/null; then
            less SP500_QUANT_SYSTEM_GUIDE.md
        elif command -v more &> /dev/null; then
            more SP500_QUANT_SYSTEM_GUIDE.md
        else
            cat SP500_QUANT_SYSTEM_GUIDE.md | head -50
            echo "..."
            echo "完整指南请查看: SP500_QUANT_SYSTEM_GUIDE.md"
        fi
        ;;
    5)
        echo "👋 退出系统"
        exit 0
        ;;
    *)
        echo "❌ 无效选项"
        exit 1
        ;;
esac

echo ""
echo "✅ 操作完成"
echo "================================"