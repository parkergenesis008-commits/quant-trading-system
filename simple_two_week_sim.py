#!/usr/bin/env python3
"""
简化版两周模拟盘演算
直接使用优化系统的信号生成逻辑
"""

import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import json
import warnings
warnings.filterwarnings('ignore')

# 添加工作空间路径
sys.path.append('/home/usera/.openclaw/workspace')

class SimpleTwoWeekSimulation:
    """简化版两周模拟"""
    
    def __init__(self, initial_capital=100000):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions = {}  # {symbol: {'shares': x, 'avg_price': y}}
        self.trade_history = []
        self.portfolio_history = []
        
        # 模拟股票池
        self.symbols = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'TSLA', 'JPM', 'JNJ', 'V', 'WMT']
        
        # 生成模拟价格数据
        self.price_data = self.generate_price_data()
        
        # 性能指标
        self.max_drawdown = 0
        self.total_return = 0
        self.sharpe_ratio = 0
        
        print(f"📊 简化版两周模拟盘演算")
        print(f"  初始资金: ${initial_capital:,.2f}")
        print(f"  模拟股票: {', '.join(self.symbols)}")
    
    def generate_price_data(self):
        """生成两周价格数据"""
        price_data = {}
        
        # 基础价格
        base_prices = {
            'AAPL': 180, 'MSFT': 420, 'GOOGL': 150, 'AMZN': 175, 'META': 485,
            'TSLA': 185, 'JPM': 195, 'JNJ': 150, 'V': 280, 'WMT': 175
        }
        
        # 生成10个交易日的数据
        dates = pd.date_range(start='2026-02-10', periods=10, freq='B')
        
        for symbol in self.symbols:
            base_price = base_prices.get(symbol, 100)
            prices = []
            current_price = base_price
            
            for i in range(10):
                # 随机日波动 (-2% 到 +2%)
                daily_change = random.uniform(-0.02, 0.02)
                current_price *= (1 + daily_change)
                
                # 添加小幅趋势
                if i > 0:
                    trend = random.uniform(-0.002, 0.002)
                    current_price *= (1 + trend)
                
                prices.append(round(current_price, 2))
            
            price_data[symbol] = pd.DataFrame({
                'date': dates,
                'price': prices
            })
        
        return price_data
    
    def generate_signals(self, day_idx):
        """生成交易信号（模拟量化系统逻辑）"""
        signals = []
        
        for symbol in self.symbols:
            df = self.price_data[symbol]
            if day_idx >= len(df):
                continue
            
            current_price = df.iloc[day_idx]['price']
            
            # 模拟三种策略信号
            # 1. 动量策略
            if day_idx >= 5:
                prev_prices = df.iloc[day_idx-5:day_idx]['price'].values
                momentum = (current_price / np.mean(prev_prices) - 1) * 100
                
                if momentum > 2:  # 上涨超过2%
                    signals.append({
                        'symbol': symbol,
                        'action': 'buy',
                        'price': current_price,
                        'confidence': min(abs(momentum) / 10, 0.8),
                        'type': 'momentum',
                        'reason': f'动量上涨{momentum:.1f}%'
                    })
                elif momentum < -2:  # 下跌超过2%
                    signals.append({
                        'symbol': symbol,
                        'action': 'sell',
                        'price': current_price,
                        'confidence': min(abs(momentum) / 10, 0.8),
                        'type': 'momentum',
                        'reason': f'动量下跌{momentum:.1f}%'
                    })
            
            # 2. 均值回归策略
            if day_idx >= 3:
                ma_3 = df.iloc[day_idx-3:day_idx]['price'].mean()
                deviation = (current_price / ma_3 - 1) * 100
                
                if deviation > 3:  # 价格高于3日均线3%以上
                    signals.append({
                        'symbol': symbol,
                        'action': 'sell',
                        'price': current_price,
                        'confidence': min(abs(deviation) / 10, 0.7),
                        'type': 'mean_reversion',
                        'reason': f'价格偏离均线{deviation:.1f}%'
                    })
                elif deviation < -3:  # 价格低于3日均线3%以上
                    signals.append({
                        'symbol': symbol,
                        'action': 'buy',
                        'price': current_price,
                        'confidence': min(abs(deviation) / 10, 0.7),
                        'type': 'mean_reversion',
                        'reason': f'价格偏离均线{deviation:.1f}%'
                    })
            
            # 3. 简单趋势策略
            if day_idx >= 2:
                prev_price = df.iloc[day_idx-1]['price']
                prev_prev_price = df.iloc[day_idx-2]['price'] if day_idx >= 2 else prev_price
                
                trend1 = (current_price / prev_price - 1) * 100
                trend2 = (prev_price / prev_prev_price - 1) * 100
                
                if trend1 > 1 and trend2 > 1:  # 连续两日上涨
                    signals.append({
                        'symbol': symbol,
                        'action': 'buy',
                        'price': current_price,
                        'confidence': 0.6,
                        'type': 'trend',
                        'reason': f'连续上涨趋势'
                    })
                elif trend1 < -1 and trend2 < -1:  # 连续两日下跌
                    signals.append({
                        'symbol': symbol,
                        'action': 'sell',
                        'price': current_price,
                        'confidence': 0.6,
                        'type': 'trend',
                        'reason': f'连续下跌趋势'
                    })
        
        # 按置信度排序
        signals.sort(key=lambda x: x['confidence'], reverse=True)
        return signals
    
    def calculate_position_size(self, symbol, action, confidence, price):
        """计算仓位大小（基于风险控制）"""
        max_position_per_trade = 0.05  # 单笔最大5%
        max_position_per_symbol = 0.10  # 单股票最大10%
        
        # 半凯利公式
        kelly_fraction = 0.5
        position_fraction = min(confidence * kelly_fraction, max_position_per_trade)
        
        if action == 'buy':
            # 检查现有持仓
            current_position_value = self.positions.get(symbol, {}).get('value', 0)
            max_additional = max_position_per_symbol * self.initial_capital - current_position_value
            
            position_value = min(self.cash * position_fraction, max_additional)
            shares = position_value / price if price > 0 else 0
            
            return shares
        
        elif action == 'sell':
            if symbol in self.positions:
                current_shares = self.positions[symbol]['shares']
                shares_to_sell = min(current_shares * position_fraction, current_shares)
                return shares_to_sell
        
        return 0
    
    def execute_trade(self, signal, day_idx):
        """执行交易"""
        symbol = signal['symbol']
        action = signal['action']
        price = signal['price']
        confidence = signal['confidence']
        
        shares = self.calculate_position_size(symbol, action, confidence, price)
        
        if shares <= 0:
            return False
        
        if action == 'buy' and self.cash >= shares * price:
            # 买入
            cost = shares * price
            commission = cost * 0.001  # 0.1%佣金
            total_cost = cost + commission
            
            if symbol not in self.positions:
                self.positions[symbol] = {
                    'shares': shares,
                    'avg_price': price,
                    'entry_day': day_idx,
                    'value': cost
                }
            else:
                # 加仓
                total_shares = self.positions[symbol]['shares'] + shares
                total_cost_basis = (self.positions[symbol]['shares'] * self.positions[symbol]['avg_price'] + 
                                   shares * price)
                self.positions[symbol]['avg_price'] = total_cost_basis / total_shares
                self.positions[symbol]['shares'] = total_shares
                self.positions[symbol]['value'] = total_shares * price
            
            self.cash -= total_cost
            
            trade_record = {
                'day': day_idx,
                'date': self.price_data[symbol].iloc[day_idx]['date'],
                'symbol': symbol,
                'action': 'buy',
                'shares': shares,
                'price': price,
                'cost': cost,
                'commission': commission,
                'total_cost': total_cost,
                'remaining_cash': self.cash,
                'signal_type': signal['type'],
                'confidence': confidence,
                'reason': signal['reason']
            }
            self.trade_history.append(trade_record)
            
            return True
        
        elif action == 'sell' and symbol in self.positions:
            # 卖出
            shares_to_sell = min(shares, self.positions[symbol]['shares'])
            proceeds = shares_to_sell * price
            commission = proceeds * 0.001  # 0.1%佣金
            net_proceeds = proceeds - commission
            
            # 计算盈亏
            avg_price = self.positions[symbol]['avg_price']
            profit_loss = (price - avg_price) * shares_to_sell
            profit_pct = (price / avg_price - 1) * 100
            
            # 更新持仓
            self.positions[symbol]['shares'] -= shares_to_sell
            if self.positions[symbol]['shares'] <= 0:
                del self.positions[symbol]
            else:
                self.positions[symbol]['value'] = self.positions[symbol]['shares'] * price
            
            self.cash += net_proceeds
            
            trade_record = {
                'day': day_idx,
                'date': self.price_data[symbol].iloc[day_idx]['date'],
                'symbol': symbol,
                'action': 'sell',
                'shares': shares_to_sell,
                'price': price,
                'proceeds': proceeds,
                'commission': commission,
                'net_proceeds': net_proceeds,
                'profit_loss': profit_loss,
                'profit_pct': profit_pct,
                'remaining_cash': self.cash,
                'signal_type': signal['type'],
                'confidence': confidence,
                'reason': signal['reason']
            }
            self.trade_history.append(trade_record)
            
            return True
        
        return False
    
    def calculate_portfolio_value(self, day_idx):
        """计算投资组合价值"""
        portfolio_value = self.cash
        
        for symbol, position in self.positions.items():
            if day_idx < len(self.price_data[symbol]):
                current_price = self.price_data[symbol].iloc[day_idx]['price']
                position_value = position['shares'] * current_price
                position['current_value'] = position_value
                position['current_price'] = current_price
                portfolio_value += position_value
        
        return portfolio_value
    
    def run_simulation(self):
        """运行模拟"""
        print("\n🚀 开始两周模拟交易...")
        
        total_days = len(self.price_data[self.symbols[0]])
        
        for day_idx in range(total_days):
            current_date = self.price_data[self.symbols[0]].iloc[day_idx]['date']
            print(f"\n📅 交易日 {day_idx+1}/{total_days}: {current_date.strftime('%Y-%m-%d')}")
            
            # 1. 生成交易信号
            signals = self.generate_signals(day_idx)
            
            # 2. 执行交易（最多3个信号）
            trades_executed = 0
            for signal in signals[:3]:
                if self.execute_trade(signal, day_idx):
                    trades_executed += 1
            
            if trades_executed > 0:
                print(f"  执行了 {trades_executed} 笔交易")
            else:
                print("  无交易执行")
            
            # 3. 计算投资组合价值
            portfolio_value = self.calculate_portfolio_value(day_idx)
            
            # 4. 记录每日表现
            daily_record = {
                'day': day_idx,
                'date': current_date,
                'cash': self.cash,
                'portfolio_value': portfolio_value,
                'positions': len(self.positions)
            }
            self.portfolio_history.append(daily_record)
            
            print(f"  现金: ${self.cash:,.2f}")
            print(f"  持仓数量: {len(self.positions)}")
            print(f"  总资产: ${portfolio_value:,.2f}")
        
        print("\n✅ 模拟交易完成")
        
        # 计算性能指标
        self.calculate_performance()
        
        # 生成报告
        self.generate_report()
        
        return True
    
    def calculate_performance(self):
        """计算性能指标"""
        if not self.portfolio_history:
            return
        
        # 提取每日总资产
        daily_values = [p['portfolio_value'] for p in self.portfolio_history]
        
        # 总收益率
        initial_value = daily_values[0] if daily_values else self.initial_capital
        final_value = daily_values[-1] if daily_values else self.initial_capital
        self.total_return = (final_value / initial_value - 1) * 100
        
        # 年化收益率（假设252个交易日）
        days = len(daily_values)
        if days > 1:
            self.annualized_return = ((1 + self.total_return/100) ** (252/days) - 1) * 100
        else:
            self.annualized_return = self.total_return
        
        # 计算最大回撤
        peak = daily_values[0]
        max_dd = 0
        
        for value in daily_values:
            if value > peak:
                peak = value
            dd = (peak - value) / peak * 100
            if dd > max_dd:
                max_dd = dd
        
        self.max_drawdown = max_dd
        
        # 计算夏普比率（简化版）
        if len(daily_values) > 1:
            returns = []
            for i in range(1, len(daily_values)):
                daily_return = (daily_values[i] / daily_values[i-1] - 1) * 100
                returns.append(daily_return)
            
            if returns:
                avg_return = np.mean(returns)
                std_return = np.std(returns)
                if std_return > 0:
                    # 假设无风险利率2%
                    self.sharpe_ratio = (avg_return - 0.02/252) / std_return * np.sqrt(252)
        
        # 计算胜率
        if self.trade_history:
            profitable_trades = [t for t in self.trade_history if t.get('profit_loss', 0) > 0]
            self.win_rate = len(profitable_trades) / len(self.trade_history) * 100 if self.trade_history else 0
            
            # 计算盈亏比
            winning_amounts = [t.get('profit_loss', 0) for t in self.trade_history if t.get('profit_loss', 0) > 0]
            losing_amounts = [abs(t.get('profit_loss', 0)) for t in self.trade_history if t.get('profit_loss', 0) < 0]
            
            avg_win = np.mean(winning_amounts) if winning_amounts else 0
            avg_loss = np.mean(losing_amounts) if losing_amounts else 0
            self.profit_loss_ratio = avg_win / avg_loss if avg_loss > 0 else 0
    
    def generate_report(self):
        """生成报告"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f'/home/usera/.openclaw/workspace/simple_simulation_report_{timestamp}.txt'
        
        with open(report_file, 'w') as f:
            f.write("=" * 60 + "\n")
            f.write("       两周模拟盘演算结果报告（简化版）\n")
            f.write("=" * 60 + "\n\n")
            
            f.write("📊 模拟概况\n")
            f.write(f"   模拟期间: 2026-02-10 至 2026-02-24\n")
            f.write(f"   初始资金: ${self.initial_capital:,.2f}\n")
            f.write(f"   交易天数: {len(self.portfolio_history)}\n")
            f.write(f"   监控股票: {', '.join(self.symbols)}\n\n")
            
            f.write("📈 性能指标\n")
            f.write(f"   最终资产: ${self.portfolio_history[-1]['portfolio_value']:,.2f}\n")
            f.write(f"   总收益率: {self.total_return:.2f}%\n")
            f.write(f"   年化收益率: {self.annualized_return:.2f}%\n")
            f.write(f"   最大回撤: {self.max_drawdown:.2f}%\n")
            f.write(f"   夏普比率: {self.sharpe_ratio:.2f}\n")
            f.write(f"   交易次数: {len(self.trade_history)}\n")
            f.write(f"   胜率: {self.win_rate:.1f}%\n")
            f.write(f"   盈亏比: {self.profit_loss_ratio:.2f}\n\n")
            
            f.write("💰 交易统计\n")
            if self.trade_history:
                profitable = len([t for t in self.trade_history if t.get('profit_loss', 0) > 0])
                losing = len([t for t in self.trade_history if t.get('profit_loss', 0) < 0])
                f.write(f"   盈利交易: {profitable} 笔\n")
                f.write(f"   亏损交易: {losing} 笔\n")
                
                total_profit = sum([t.get('profit_loss', 0) for t in self.trade_history if t.get('profit_loss', 0) > 0])
                total_loss = abs(sum([t.get('profit_loss', 0) for t in self.trade_history if t.get('profit_loss', 0) < 0]))
                f.write(f"   总盈利: ${total_profit:,.2f}\n")
                f.write(f"   总亏损: ${total_loss:,.2f}\n")
                f.write(f"   净收益: ${total_profit - total_loss:,.2f}\n\n")
            
            f.write("📊 风险控制评估\n")
            if self.max_drawdown <= 5:
                f.write("   ✅ 最大回撤控制在5%以内 (优秀)\n")
            elif self.max_drawdown <= 8:
                f.write("   ⚠️  最大回撤在5-8%之间 (可接受)\n")
            else:
                f.write("   ❌ 最大回撤超过8% (需要优化)\n")
            
            if self.sharpe_ratio >= 2:
                f.write("   ✅ 夏普比率优秀 (≥2.0)\n")
            elif self.sharpe_ratio >= 1:
                f.write("   ⚠️  夏普比率一般 (1.0-2.0)\n")
            else:
                f.write("   ❌ 夏普比率较低 (<1.0)\n")
            
            if self.win_rate >= 40:
                f.write("   ✅ 胜率良好 (≥40%)\n")
            elif self.win_rate >= 30:
                f.write("   ⚠️  胜率一般 (30-40%)\n")
            else:
                f.write("   ❌ 胜率较低 (<30%)\n\n")
            
            f.write("📋 交易详情\n")
            if self.trade_history:
                f.write("   最近5笔交易:\n")
                for trade in self.trade_history[-5:]:
                    action = "买入" if trade['action'] == 'buy' else "卖出"
                    profit = trade.get('profit_loss', 0)
                    profit_str = f"+${profit:,.2f}" if profit > 0 else f"-${abs(profit):,.2f}"
                    f.write(f"     {trade['date'].strftime('%m-%d')} {action} {trade['symbol']} "
                           f"{trade['shares']:.2f}股 @ ${trade['price']:.2f} "
                           f"盈亏: {profit_str}\n")
            
            f.write(f"\n📋 报告信息\n")
            f.write(f"   生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"   报告文件: {report_file}\n")
        
        print(f"✅ 报告已保存到: {report_file}")
        
        # 打印关键结果
        print("\n" + "=" * 60)
        print("关键结果摘要:")
        print(f"  初始资金: ${self.initial_capital:,.2f}")
        print(f"  最终资产: ${self.portfolio_history[-1]['portfolio_value']:,.2f}")
        print(f"  总收益率: {self.total_return:.2f}%")
        print(f"  年化收益率: {self.annualized_return:.2f}%")
        print(f"  最大回撤: {self.max_drawdown:.2f}%")
        print(f"  夏普比率: {self.sharpe_ratio:.2f}")
        print(f"  交易次数: {len(self.trade_history)}")
        print(f"  胜率: {self.win_rate:.1f}%")
        print(f"  盈亏比: {self.profit_loss_ratio:.2f}")
        print("=" * 60)
        
        # 风险控制评估
        print("\n📊 风险控制评估:")
        if self.max_drawdown <= 5:
            print("  ✅ 最大回撤控制在5%以内 (优秀)")
        elif self.max_drawdown <= 8:
            print("  ⚠️  最大回撤在5-8%之间 (可接受)")
        else:
            print("  ❌ 最大回撤超过8% (需要优化)")
        
        if self.sharpe_ratio >= 2:
            print("  ✅ 夏普比率优秀 (≥2.0)")
        elif self.sharpe_ratio >= 1:
            print("  ⚠️  夏普比率一般 (1.0-2.0)")
        else:
            print("  ❌ 夏普比率较低 (<1.0)")
        
        if self.win_rate >= 40:
            print("  ✅ 胜率良好 (≥40%)")
        elif self.win_rate >= 30:
            print("  ⚠️  胜率一般 (30-40%)")
        else:
            print("  ❌ 胜率较低 (<30%)")


def main():
    """主函数"""
    print("🚀 开始简化版两周模拟盘演算...")
    
    # 创建模拟实例
    simulation = SimpleTwoWeekSimulation(initial_capital=100000)
    
    # 运行模拟
    success = simulation.run_simulation()
    
    if success:
        print("\n✅ 两周模拟盘演算完成!")
        return 0
    else:
        print("\n❌ 模拟失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())