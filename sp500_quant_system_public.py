#!/usr/bin/env python3
"""
标普500量化交易系统 - 公开版
基础交易框架，不包含敏感策略细节
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class SP500QuantSystemPublic:
    """
    公开版标普500量化交易系统
    基础框架，适合学习和研究使用
    """
    
    def __init__(self, initial_capital=100000):
        """
        初始化系统
        
        Args:
            initial_capital: 初始资金
        """
        self.initial_capital = initial_capital
        self.portfolio = {
            "cash": initial_capital,
            "positions": {},
            "total_value": initial_capital,
            "history": []
        }
        
        # 基础配置
        self.config = {
            "trading": {
                "commission": 0.001,  # 0.1%交易佣金
                "max_position_size": 0.10,  # 单只股票最大仓位10%
                "max_portfolio_exposure": 0.50,  # 总仓位最大50%
                "stop_loss": 0.08,  # 8%止损
                "take_profit": 0.15,  # 15%止盈
            },
            "risk": {
                "max_drawdown_target": 0.10,  # 最大回撤目标10%
                "volatility_adjustment": True,  # 波动率调整仓位
            },
            "data": {
                "cache_days": 7,  # 数据缓存天数
                "refresh_interval": 3600,  # 数据刷新间隔(秒)
            }
        }
        
        # 数据缓存
        self.data_cache = {}
        self.last_update = {}
        
        # 交易历史
        self.trade_history = []
        self.performance_metrics = {}
        
        print(f"✅ 标普500量化交易系统初始化完成")
        print(f"   初始资金: ${initial_capital:,.2f}")
        print(f"   风险配置: 最大回撤目标{self.config['risk']['max_drawdown_target']*100}%")
    
    def fetch_stock_data(self, symbol, period="1mo", interval="1d"):
        """
        获取股票数据
        
        Args:
            symbol: 股票代码
            period: 时间周期
            interval: 时间间隔
            
        Returns:
            DataFrame with stock data
        """
        try:
            # 检查缓存
            cache_key = f"{symbol}_{period}_{interval}"
            if cache_key in self.data_cache:
                cache_age = (datetime.now() - self.last_update[cache_key]).total_seconds()
                if cache_age < self.config["data"]["refresh_interval"]:
                    return self.data_cache[cache_key]
            
            # 获取新数据
            stock = yf.Ticker(symbol)
            df = stock.history(period=period, interval=interval)
            
            if df.empty:
                print(f"⚠️  无法获取{symbol}的数据")
                return None
            
            # 计算技术指标
            df = self._calculate_technical_indicators(df)
            
            # 更新缓存
            self.data_cache[cache_key] = df
            self.last_update[cache_key] = datetime.now()
            
            return df
            
        except Exception as e:
            print(f"❌ 获取{symbol}数据时出错: {e}")
            return None
    
    def _calculate_technical_indicators(self, df):
        """
        计算技术指标
        
        Args:
            df: 股票数据DataFrame
            
        Returns:
            添加技术指标的DataFrame
        """
        # 简单移动平均线
        df['SMA_20'] = df['Close'].rolling(window=20).mean()
        df['SMA_50'] = df['Close'].rolling(window=50).mean()
        
        # 指数移动平均线
        df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
        df['EMA_26'] = df['Close'].ewm(span=26, adjust=False).mean()
        
        # MACD
        df['MACD'] = df['EMA_12'] - df['EMA_26']
        df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_Histogram'] = df['MACD'] - df['MACD_Signal']
        
        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # 布林带
        df['BB_Middle'] = df['Close'].rolling(window=20).mean()
        bb_std = df['Close'].rolling(window=20).std()
        df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
        df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)
        
        return df
    
    def generate_trading_signals(self, df):
        """
        生成交易信号（基础版本）
        
        Args:
            df: 包含技术指标的股票数据
            
        Returns:
            交易信号字典
        """
        if df is None or len(df) < 50:
            return {"signal": "HOLD", "confidence": 0.0}
        
        latest = df.iloc[-1]
        
        # 基础信号逻辑
        signals = []
        confidences = []
        
        # 1. 趋势信号
        if latest['SMA_20'] > latest['SMA_50']:
            signals.append("BUY")
            confidences.append(0.3)
        else:
            signals.append("SELL")
            confidences.append(0.3)
        
        # 2. MACD信号
        if latest['MACD'] > latest['MACD_Signal']:
            signals.append("BUY")
            confidences.append(0.2)
        else:
            signals.append("SELL")
            confidences.append(0.2)
        
        # 3. RSI信号
        if latest['RSI'] < 30:
            signals.append("BUY")
            confidences.append(0.3)
        elif latest['RSI'] > 70:
            signals.append("SELL")
            confidences.append(0.3)
        else:
            signals.append("HOLD")
            confidences.append(0.1)
        
        # 统计信号
        buy_count = signals.count("BUY")
        sell_count = signals.count("SELL")
        
        if buy_count > sell_count:
            final_signal = "BUY"
            avg_confidence = sum(c for s, c in zip(signals, confidences) if s == "BUY") / buy_count
        elif sell_count > buy_count:
            final_signal = "SELL"
            avg_confidence = sum(c for s, c in zip(signals, confidences) if s == "SELL") / sell_count
        else:
            final_signal = "HOLD"
            avg_confidence = 0.5
        
        return {
            "signal": final_signal,
            "confidence": avg_confidence,
            "details": {
                "trend": signals[0],
                "macd": signals[1],
                "rsi": signals[2]
            }
        }
    
    def calculate_position_size(self, signal, confidence, current_price, portfolio_value):
        """
        计算仓位大小
        
        Args:
            signal: 交易信号
            confidence: 信号置信度
            current_price: 当前价格
            portfolio_value: 投资组合价值
            
        Returns:
            建议的股票数量
        """
        if signal == "HOLD" or confidence < 0.5:
            return 0
        
        # 基础仓位计算
        max_position_value = portfolio_value * self.config["trading"]["max_position_size"]
        
        # 根据置信度调整
        position_value = max_position_value * confidence
        
        # 计算股票数量
        shares = int(position_value / current_price)
        
        return max(shares, 0)
    
    def execute_trade(self, symbol, signal, shares, price, timestamp):
        """
        执行交易
        
        Args:
            symbol: 股票代码
            signal: 交易信号
            shares: 股票数量
            price: 交易价格
            timestamp: 交易时间
            
        Returns:
            交易结果
        """
        if shares == 0:
            return {"status": "SKIPPED", "reason": "零股交易"}
        
        commission = price * shares * self.config["trading"]["commission"]
        total_cost = (price * shares) + commission
        
        if signal == "BUY":
            if total_cost > self.portfolio["cash"]:
                return {"status": "FAILED", "reason": "资金不足"}
            
            # 执行买入
            self.portfolio["cash"] -= total_cost
            if symbol in self.portfolio["positions"]:
                self.portfolio["positions"][symbol]["shares"] += shares
                self.portfolio["positions"][symbol]["cost"] += total_cost
            else:
                self.portfolio["positions"][symbol] = {
                    "shares": shares,
                    "cost": total_cost,
                    "entry_price": price,
                    "entry_time": timestamp
                }
            
            trade_record = {
                "timestamp": timestamp,
                "symbol": symbol,
                "action": "BUY",
                "shares": shares,
                "price": price,
                "commission": commission,
                "total_cost": total_cost
            }
            
        elif signal == "SELL":
            if symbol not in self.portfolio["positions"]:
                return {"status": "FAILED", "reason": "无持仓"}
            
            position = self.portfolio["positions"][symbol]
            if shares > position["shares"]:
                shares = position["shares"]  # 卖出全部持仓
            
            # 执行卖出
            sale_value = price * shares
            commission = sale_value * self.config["trading"]["commission"]
            net_proceeds = sale_value - commission
            
            self.portfolio["cash"] += net_proceeds
            position["shares"] -= shares
            
            # 计算盈亏
            cost_per_share = position["cost"] / (position["shares"] + shares)
            pnl = (price - cost_per_share) * shares
            
            trade_record = {
                "timestamp": timestamp,
                "symbol": symbol,
                "action": "SELL",
                "shares": shares,
                "price": price,
                "commission": commission,
                "sale_value": sale_value,
                "pnl": pnl
            }
            
            # 如果持仓为0，移除该股票
            if position["shares"] == 0:
                del self.portfolio["positions"][symbol]
        
        # 更新投资组合价值
        self._update_portfolio_value(price, timestamp)
        
        # 记录交易
        self.trade_history.append(trade_record)
        
        return {"status": "SUCCESS", "trade": trade_record}
    
    def _update_portfolio_value(self, price, timestamp):
        """
        更新投资组合价值
        
        Args:
            price: 当前价格（用于计算持仓价值）
            timestamp: 时间戳
        """
        # 计算持仓价值
        positions_value = 0
        for symbol, position in self.portfolio["positions"].items():
            positions_value += position["shares"] * price
        
        # 更新总价值
        self.portfolio["total_value"] = self.portfolio["cash"] + positions_value
        
        # 记录历史
        self.portfolio["history"].append({
            "timestamp": timestamp,
            "cash": self.portfolio["cash"],
            "positions_value": positions_value,
            "total_value": self.portfolio["total_value"]
        })
    
    def run_backtest(self, symbols, start_date, end_date):
        """
        运行回测
        
        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            回测结果
        """
        print(f"🔍 开始回测: {start_date} 到 {end_date}")
        print(f"   测试股票: {', '.join(symbols[:5])}{'...' if len(symbols) > 5 else ''}")
        
        # 模拟交易循环
        current_date = pd.to_datetime(start_date)
        end_date = pd.to_datetime(end_date)
        
        while current_date <= end_date:
            for symbol in symbols:
                # 获取数据
                df = self.fetch_stock_data(symbol, period="1mo")
                if df is None or len(df) < 2:
                    continue
                
                # 生成信号
                signal_data = self.generate_trading_signals(df)
                
                # 计算仓位
                current_price = df.iloc[-1]['Close']
                shares = self.calculate_position_size(
                    signal_data["signal"],
                    signal_data["confidence"],
                    current_price,
                    self.portfolio["total_value"]
                )
                
                # 执行交易
                if shares > 0:
                    self.execute_trade(
                        symbol,
                        signal_data["signal"],
                        shares,
                        current_price,
                        current_date
                    )
            
            # 移动到下一天
            current_date += timedelta(days=1)
        
        # 计算绩效指标
        self._calculate_performance_metrics()
        
        return self.performance_metrics
    
    def _calculate_performance_metrics(self):
        """
        计算绩效指标
        """
        if not self.portfolio["history"]:
            return
        
        # 提取价值历史
        values = [h["total_value"] for h in self.portfolio["history"]]
        
        # 计算收益率
        final_value = values[-1]
        total_return = (final_value - self.initial_capital) / self.initial_capital
        
        # 计算最大回撤
        peak = values[0]
        max_drawdown = 0
        
        for value in values:
            if value > peak:
                peak = value
            drawdown = (peak - value) / peak
            if drawdown > max_drawdown:
                max_drawdown = drawdown
        
        # 计算夏普比率（简化版）
        returns = np.diff(values) / values[:-1]
        if len(returns) > 0:
            sharpe_ratio = np.mean(returns) / np.std(returns) * np.sqrt(252) if np.std(returns) > 0 else 0
        else:
            sharpe_ratio = 0
        
        # 交易统计
        total_trades = len(self.trade_history)
        profitable_trades = sum(1 for t in self.trade_history if t.get("pnl", 0) > 0)
        win_rate = profitable_trades / total_trades if total_trades > 0 else 0
        
        self.performance_metrics = {
            "initial_capital": self.initial_capital,
            "final_value": final_value,
            "total_return": total_return,
            "max_drawdown": max_drawdown,
            "sharpe_ratio": sharpe_ratio,
            "total_trades": total_trades,
            "profitable_trades": profitable_trades,
            "win_rate": win_rate,
            "trade_history": self.trade_history[-10:] if total_trades > 10 else self.trade_history
        }
    
    def generate_report(self):
        """
        生成绩效报告
        """
        if not self.performance_metrics:
            print("⚠️  请先运行回测")
            return
        
        metrics = self.performance_metrics
        
        report = f"""
📊 量化交易系统绩效报告
{'='*50}

💰 资金表现
   初始资金: ${metrics['initial_capital']:,.2f}
   最终价值: ${metrics['final_value']:,.2f}
   总收益率: {metrics['total_return']*100:.2f}%

📈 风险指标
   最大回撤: {metrics['max_drawdown']*100:.2f}%
   夏普比率: {metrics['sharpe_ratio']:.2f}

📊 交易统计
   总交易次数: {metrics['total_trades']}
   盈利交易: {metrics['profitable_trades']}
   胜率: {metrics['win_rate']*100:.2f}%

📝 最近交易记录
"""
        
        for trade in metrics['trade_history']:
            action = "买入" if trade['action'] == "BUY" else "卖出"
            report += f"   {trade['timestamp'].strftime('%Y-%m-%d')} {action} {trade['symbol']} {trade['shares']}股 @ ${trade['price']:.2f}\n"
            if 'pnl' in trade:
                report += f"     盈亏: ${trade['pnl']:,.2f}\n"
        
        return report


def main():
    """
    主函数 - 演示如何使用系统
    """
    print("🚀 标普500量化交易系统 - 公开演示版")
    print("="*50)
    
    # 初始化系统
    system = SP500QuantSystemPublic(initial_capital=100000)
    
    # 测试股票列表（标普500成分股示例）
    test_symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
    
    # 运行回测
    start_date = "2024-01-01"
    end_date = "2024-12-31"
    
    print(f"\n📅 回测期间: {start_date} 到 {end_date}")
    print(f"📈 测试股票: {', '.join(test_symbols)}")
    
    metrics = system.run_backtest(test_symbols, start_date, end_date)
    
    # 生成报告
    report = system.generate_report()
    print(report)
    
