#!/usr/bin/env python3
"""
实用标普500量化交易系统回测
使用本地数据或模拟数据进行回测
"""

import sys
sys.path.append('.')

print("🚀 实用标普500量化交易系统回测")
print("=" * 60)

try:
    from sp500_quant_system import SP500QuantSystem
    
    # 创建系统实例
    print("📦 初始化量化交易系统...")
    system = SP500QuantSystem()
    print("✅ 系统初始化完成")
    
    # 显示系统信息
    print(f"\n⚙️ 系统配置:")
    print(f"   初始资金: ${system.config['trading']['initial_capital']:,}")
    print(f"   监控股票: {len(system.sp500_symbols)}只标普500成分股")
    print(f"   交易策略: {sum(system.config['strategies'].values())}种策略启用")
    
    # 选择回测模式
    print("\n📊 选择回测模式:")
    print("   1. 快速模拟回测 (使用模拟数据，立即运行)")
    print("   2. 本地数据回测 (需要CSV数据文件)")
    print("   3. API数据回测 (需要Alpha Vantage API)")
    
    choice = input("\n请选择模式 (1-3): ").strip()
    
    if choice == "1":
        print("\n🔍 运行快速模拟回测...")
        
        # 使用模拟数据进行回测
        import pandas as pd
        import numpy as np
        from datetime import datetime, timedelta
        
        # 创建模拟数据生成器
        def generate_mock_stock_data(symbol, days=252):
            """生成一年的模拟股票数据"""
            dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
            
            # 基础价格
            base_price = np.random.uniform(50, 500)
            
            # 生成价格序列（带随机游走和趋势）
            prices = []
            current = base_price
            for i in range(days):
                # 随机波动 + 轻微上升趋势
                change = np.random.normal(0.0005, 0.02)  # 平均每日上涨0.05%
                current = max(10, current * (1 + change))  # 防止价格归零
                prices.append(current)
            
            # 创建OHLC数据
            data = pd.DataFrame({
                'Open': [p * (1 + np.random.uniform(-0.01, 0.01)) for p in prices],
                'High': [p * (1 + np.random.uniform(0, 0.03)) for p in prices],
                'Low': [p * (1 - np.random.uniform(0, 0.03)) for p in prices],
                'Close': prices,
                'Volume': np.random.randint(1000000, 10000000, days)
            }, index=dates)
            
            return data
        
        # 修改系统的数据获取方法
        original_fetch = system.fetch_stock_data
        system.fetch_stock_data = lambda symbol, period="1y": generate_mock_stock_data(symbol)
        
        # 运行回测
        print("📅 回测时间范围: 2024年全年")
        backtest_results = system.run_backtest('2024-01-01', '2024-12-31')
        
    elif choice == "2":
        print("\n📁 本地数据回测模式")
        print("   需要将CSV数据文件放在 sp500_data/ 目录下")
        print("   文件命名格式: SYMBOL.csv (如: AAPL.csv)")
        
        # 检查数据目录
        import os
        data_dir = "sp500_data"
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        
        csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
        
        if csv_files:
            print(f"\n✅ 找到 {len(csv_files)} 个CSV数据文件:")
            for f in csv_files[:10]:  # 显示前10个
                print(f"   - {f}")
            if len(csv_files) > 10:
                print(f"   ... 还有 {len(csv_files)-10} 个文件")
            
            # 这里可以添加CSV数据加载逻辑
            print("\n⚠️  CSV数据加载功能待实现")
            print("   暂时切换到模拟回测模式")
            choice = "1"
        else:
            print("\n❌ 未找到CSV数据文件")
            print("   切换到模拟回测模式")
            choice = "1"
            
    elif choice == "3":
        print("\n🌐 API数据回测模式")
        print("   需要配置Alpha Vantage API密钥")
        
        api_key = system.api_key
        if api_key and api_key != "PLP9CLVFP2P5ZZ28":  # 默认密钥
            print(f"✅ 使用API密钥: {api_key[:8]}...")
            # 这里可以添加API数据获取逻辑
            print("⚠️  API数据获取功能待完善")
            print("   暂时切换到模拟回测模式")
            choice = "1"
        else:
            print("❌ 需要有效的Alpha Vantage API密钥")
            print("   切换到模拟回测模式")
            choice = "1"
    
    else:
        print("❌ 无效选择，使用默认模拟回测")
        choice = "1"
    
    # 如果选择了模拟回测但还没有运行
    if choice == "1" and 'backtest_results' not in locals():
        # 使用模拟数据进行回测
        import pandas as pd
        import numpy as np
        from datetime import datetime, timedelta
        
        def generate_mock_stock_data(symbol, days=252):
            dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
            base_price = np.random.uniform(50, 500)
            
            prices = []
            current = base_price
            for i in range(days):
                change = np.random.normal(0.0005, 0.02)
                current = max(10, current * (1 + change))
                prices.append(current)
            
            data = pd.DataFrame({
                'Open': [p * (1 + np.random.uniform(-0.01, 0.01)) for p in prices],
                'High': [p * (1 + np.random.uniform(0, 0.03)) for p in prices],
                'Low': [p * (1 - np.random.uniform(0, 0.03)) for p in prices],
                'Close': prices,
                'Volume': np.random.randint(1000000, 10000000, days)
            }, index=dates)
            
            return data
        
        original_fetch = system.fetch_stock_data
        system.fetch_stock_data = lambda symbol, period="1y": generate_mock_stock_data(symbol)
        
        print("\n🔍 运行模拟回测 (2024年)...")
        backtest_results = system.run_backtest('2024-01-01', '2024-12-31')
    
    # 显示回测结果
    if 'backtest_results' in locals() and backtest_results and 'performance' in backtest_results:
        perf = backtest_results['performance']
        
        print("\n" + "=" * 60)
        print("📊 回测结果报告")
        print("=" * 60)
        
        # 基本表现
        print("\n💰 投资表现:")
        print(f"   初始资金:      ${perf['initial_capital']:,.2f}")
        print(f"   最终价值:      ${perf['final_value']:,.2f}")
        
        return_color = "🟢" if perf['total_return_pct'] > 0 else "🔴"
        print(f"   总收益率:      {return_color} {perf['total_return_pct']:+.2f}%")
        print(f"   年化收益率:    {return_color} {perf['annual_return_pct']:+.2f}%")
        
        # 交易统计
        print("\n📈 交易统计:")
        print(f"   总交易次数:    {perf['total_trades']}")
        print(f"   盈利交易:      {perf['winning_trades']}")
        print(f"   亏损交易:      {perf['losing_trades']}")
        
        win_rate_color = "🟢" if perf['win_rate_pct'] > 50 else "🟡" if perf['win_rate_pct'] > 40 else "🔴"
        print(f"   胜率:          {win_rate_color} {perf['win_rate_pct']:.1f}%")
        
        # 盈利质量
        print("\n🎯 盈利质量:")
        print(f"   平均盈利:      ${perf['avg_win']:,.2f}")
        print(f"   平均亏损:      ${perf['avg_loss']:,.2f}")
        
        pf_color = "🟢" if perf['profit_factor'] > 1.5 else "🟡" if perf['profit_factor'] > 1.0 else "🔴"
        print(f"   盈亏比:        {pf_color} {perf['profit_factor']:.2f}")
        
        # 风险指标
        print("\n⚠️  风险指标:")
        
        dd_color = "🟢" if perf['max_drawdown'] < 15 else "🟡" if perf['max_drawdown'] < 25 else "🔴"
        print(f"   最大回撤:      {dd_color} {perf['max_drawdown']:.2f}%")
        
        sharpe_color = "🟢" if perf['sharpe_ratio'] > 1.0 else "🟡" if perf['sharpe_ratio'] > 0 else "🔴"
        print(f"   夏普比率:      {sharpe_color} {perf['sharpe_ratio']:.2f}")
        
        # 性能评估
        print("\n📋 性能评估:")
        print("-" * 40)
        
        assessments = []
        
        # 收益率评估
        if perf['total_return_pct'] > 20:
            assessments.append("✅ 收益率优秀 (>20%)")
        elif perf['total_return_pct'] > 0:
            assessments.append("⚠️  收益率一般 (0-20%)")
        else:
            assessments.append("❌ 收益率负值")
        
        # 风险控制评估
        if perf['max_drawdown'] < 15:
            assessments.append("✅ 风险控制优秀 (回撤<15%)")
        elif perf['max_drawdown'] < 25:
            assessments.append("⚠️  风险控制一般 (回撤15-25%)")
        else:
            assessments.append("❌ 风险控制差 (回撤>25%)")
        
        # 交易质量评估
        if perf['win_rate_pct'] > 55 and perf['profit_factor'] > 1.5:
            assessments.append("✅ 交易质量优秀")
        elif perf['win_rate_pct'] > 45 or perf['profit_factor'] > 1.2:
            assessments.append("⚠️  交易质量一般")
        else:
            assessments.append("❌ 交易质量差")
        
        # 夏普比率评估
        if perf['sharpe_ratio'] > 1.0:
            assessments.append("✅ 风险调整收益优秀")
        elif perf['sharpe_ratio'] > 0.5:
            assessments.append("⚠️  风险调整收益一般")
        else:
            assessments.append("❌ 风险调整收益差")
        
        for assessment in assessments:
            print(f"   {assessment}")
        
        # 显示交易历史
        if backtest_results['history']:
            print(f"\n📈 交易历史 (共{len(backtest_results['history'])}笔):")
            print("-" * 70)
            
            # 按盈利排序
            sorted_history = sorted(backtest_results['history'], 
                                  key=lambda x: x['profit'], 
                                  reverse=True)
            
            for trade in sorted_history[:10]:  # 显示前10笔
                action_icon = "📈" if trade['action'] == 'BUY' else "📉"
                profit_color = "🟢" if trade['profit'] > 0 else "🔴"
                print(f"{action_icon} {trade['date']} {trade['symbol']:6s} "
                      f"{trade['action']:10s} {trade['shares']:4d}股 "
                      f"@ ${trade['price']:7.2f} "
                      f"{profit_color} ${trade['profit']:8.2f} ({trade['profit_pct']:6.1f}%)")
            
            if len(sorted_history) > 10:
                print(f"   ... 还有 {len(sorted_history)-10} 笔交易")
        
        # 生成优化建议
        print("\n💡 优化建议:")
        print("-" * 40)
        
        suggestions = []
        
        if perf['total_return_pct'] <= 0:
            suggestions.append("1. 调整策略参数或尝试不同策略组合")
        
        if perf['max_drawdown'] > 20:
            suggestions.append("2. 加强止损机制，降低仓位限制")
        
        if perf['win_rate_pct'] < 40:
            suggestions.append("3. 优化信号生成，提高信号准确性")
        
        if perf['profit_factor'] < 1.0:
            suggestions.append("4. 改进止盈策略，提高盈亏比")
        
        if perf['total_trades'] < 10:
            suggestions.append("5. 放宽交易条件，增加交易机会")
        
        if not suggestions:
            suggestions.append("系统表现良好，继续保持当前配置")
        
        for i, suggestion in enumerate(suggestions, 1):
            print(f"   {suggestion}")
        
        print("\n✅ 回测完成!")
        
    else:
        print("❌ 回测失败或未返回有效结果")
        
except Exception as e:
    print(f"❌ 回测过程中出错: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("🎯 下一步行动建议:")
print("1. 使用真实历史数据进行回测验证")
print("2. 基于回测结果优化策略参数")
print("3. 运行更长时间范围的回测")
print("4. 测试不同市场环境下的表现")
print("5. 准备模拟账户进行实盘测试")