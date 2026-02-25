#!/usr/bin/env python3
"""
标普500量化交易系统 - 优化版
专注于控制最大回撤在10%以内，同时保持其他性能指标
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class SP500QuantSystemOptimized:
    """
    优化版标普500量化交易系统
    重点优化风险管理，控制最大回撤在10%以内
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
        
        # 优化配置 - 严格控制风险
        self.config = {
            "trading": {
                "commission": 0.001,  # 0.1%交易佣金
                "max_position_size": 0.15,  # 单只股票最大仓位15%
                "max_portfolio_exposure": 0.50,  # 总仓位最大50%
                "stop_loss": 0.08,  # 8%止损
                "take_profit": 0.15,  # 15%止盈
                "trailing_stop": 0.05,  # 5%移动止损
                "min_confidence": 0.70,  # 最小信号置信度70%
                "max_daily_trades": 2,  # 每日最大交易次数
            },
            "risk": {
                "max_drawdown_target": 0.10,  # 最大回撤目标10%
                "volatility_adjustment": True,  # 波动率调整仓位
                "correlation_limit": 0.70,  # 相关性限制
                "sector_diversification": True,  # 行业分散
                "position_sizing_method": "kelly",  # 凯利公式仓位管理
            },
            "signals": {
                "momentum_weight": 0.30,
                "mean_reversion_weight": 0.25,
                "trend_weight": 0.25,
                "volatility_weight": 0.20,
                "require_multiple_confirmations": True,
            }
        }
        
        # 交易记录
        self.trades = []
        self.performance_metrics = {}
        
    def fetch_stock_data(self, symbol, period="1y", interval="1d"):
        """
        获取股票数据
        
        Args:
            symbol: 股票代码
            period: 时间周期
            interval: 数据间隔
            
        Returns:
            DataFrame: 股票数据
        """
        try:
            stock = yf.Ticker(symbol)
            df = stock.history(period=period, interval=interval)
            return df
        except Exception as e:
            print(f"获取{symbol}数据失败: {e}")
            return None
    
    def calculate_technical_indicators(self, df):
        """
        计算技术指标 - 优化版
        
        Args:
            df: 股票数据
            
        Returns:
            DataFrame: 包含技术指标的数据
        """
        if df is None or len(df) < 20:
            return df
        
        # 价格数据
        df['returns'] = df['Close'].pct_change()
        
        # 移动平均线
        df['SMA_20'] = df['Close'].rolling(window=20).mean()
        df['SMA_50'] = df['Close'].rolling(window=50).mean()
        df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
        df['EMA_26'] = df['Close'].ewm(span=26, adjust=False).mean()
        
        # MACD
        df['MACD'] = df['EMA_12'] - df['EMA_26']
        df['MACD_signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_hist'] = df['MACD'] - df['MACD_signal']
        
        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # 布林带
        df['BB_middle'] = df['Close'].rolling(window=20).mean()
        bb_std = df['Close'].rolling(window=20).std()
        df['BB_upper'] = df['BB_middle'] + 2 * bb_std
        df['BB_lower'] = df['BB_middle'] - 2 * bb_std
        df['BB_width'] = (df['BB_upper'] - df['BB_lower']) / df['BB_middle']
        
        # 波动率指标
        df['volatility_20'] = df['returns'].rolling(window=20).std() * np.sqrt(252)
        df['ATR'] = self.calculate_atr(df)
        
        # 动量指标
        df['momentum_10'] = df['Close'] / df['Close'].shift(10) - 1
        df['momentum_20'] = df['Close'] / df['Close'].shift(20) - 1
        
        # 成交量指标
        df['volume_sma'] = df['Volume'].rolling(window=20).mean()
        df['volume_ratio'] = df['Volume'] / df['volume_sma']
        
        return df
    
    def calculate_atr(self, df, period=14):
        """
        计算平均真实波幅(ATR)
        
        Args:
            df: 股票数据
            period: ATR周期
            
        Returns:
            Series: ATR值
        """
        high = df['High']
        low = df['Low']
        close = df['Close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        
        return atr
    
    def generate_signals(self, df):
        """
        生成交易信号 - 优化版，更严格的条件
        
        Args:
            df: 包含技术指标的数据
            
        Returns:
            dict: 交易信号和置信度
        """
        if df is None or len(df) < 50:
            return {"signal": "HOLD", "confidence": 0.0}
        
        latest = df.iloc[-1]
        
        # 初始化信号分数
        signal_score = 0
        max_score = 0
        
        # 1. 动量信号 (权重30%)
        momentum_score = 0
        if latest['momentum_10'] > 0.05:  # 10日动量>5%
            momentum_score += 1
        if latest['momentum_20'] > 0.08:  # 20日动量>8%
            momentum_score += 1
        if latest['Close'] > latest['SMA_20'] > latest['SMA_50']:  # 多头排列
            momentum_score += 2
        
        signal_score += momentum_score * self.config["signals"]["momentum_weight"]
        max_score += 4 * self.config["signals"]["momentum_weight"]
        
        # 2. 均值回归信号 (权重25%)
        mean_reversion_score = 0
        bb_position = (latest['Close'] - latest['BB_lower']) / (latest['BB_upper'] - latest['BB_lower'])
        
        if bb_position < 0.2:  # 接近布林带下轨
            mean_reversion_score += 2
        elif bb_position > 0.8:  # 接近布林带上轨
            mean_reversion_score -= 2
        
        if latest['RSI'] < 30:  # 超卖
            mean_reversion_score += 1
        elif latest['RSI'] > 70:  # 超买
            mean_reversion_score -= 1
        
        signal_score += mean_reversion_score * self.config["signals"]["mean_reversion_weight"]
        max_score += 4 * self.config["signals"]["mean_reversion_weight"]
        
        # 3. 趋势信号 (权重25%)
        trend_score = 0
        if latest['MACD'] > latest['MACD_signal'] and latest['MACD_hist'] > 0:
            trend_score += 2
        elif latest['MACD'] < latest['MACD_signal'] and latest['MACD_hist'] < 0:
            trend_score -= 2
        
        signal_score += trend_score * self.config["signals"]["trend_weight"]
        max_score += 4 * self.config["signals"]["trend_weight"]
        
        # 4. 波动率信号 (权重20%)
        volatility_score = 0
        if latest['volatility_20'] < 0.20:  # 低波动率环境
            volatility_score += 1
        elif latest['volatility_20'] > 0.40:  # 高波动率环境
            volatility_score -= 2
        
        if latest['BB_width'] < 0.10:  # 布林带收窄，可能突破
            volatility_score += 1
        
        signal_score += volatility_score * self.config["signals"]["volatility_weight"]
        max_score += 4 * self.config["signals"]["volatility_weight"]
        
        # 计算置信度
        if max_score > 0:
            confidence = abs(signal_score) / max_score
        else:
            confidence = 0.0
        
        # 生成最终信号
        if signal_score > 1.0 and confidence >= self.config["trading"]["min_confidence"]:
            signal = "BUY"
        elif signal_score < -1.0 and confidence >= self.config["trading"]["min_confidence"]:
            signal = "SELL"
        else:
            signal = "HOLD"
            confidence = 0.0
        
        return {
            "signal": signal,
            "confidence": confidence,
            "score": signal_score,
            "details": {
                "momentum": momentum_score,
                "mean_reversion": mean_reversion_score,
                "trend": trend_score,
                "volatility": volatility_score,
                "price": latest['Close'],
                "rsi": latest['RSI'],
                "volatility_20": latest['volatility_20']
            }
        }
    
    def calculate_position_size(self, symbol, price, signal_info):
        """
        计算仓位大小 - 使用凯利公式优化
        
        Args:
            symbol: 股票代码
            price: 当前价格
            signal_info: 信号信息
            
        Returns:
            int: 股数
        """
        # 获取可用资金
        available_cash = self.portfolio["cash"]
        
        # 计算最大允许仓位
        max_position_value = self.initial_capital * self.config["trading"]["max_position_size"]
        
        # 使用凯利公式计算最优仓位比例
        # f* = p - q/b
        # 其中 p=胜率, q=1-p, b=盈亏比
        
        # 假设参数（可根据历史回测调整）
        win_rate = 0.35  # 保守估计胜率35%
        profit_loss_ratio = 2.5  # 盈亏比2.5
        
        if profit_loss_ratio > 0:
            kelly_fraction = win_rate - ((1 - win_rate) / profit_loss_ratio)
        else:
            kelly_fraction = 0.1  # 默认10%
        
        # 应用风险控制：使用半凯利或更保守
        conservative_kelly = kelly_fraction * 0.5  # 半凯利
        
        # 根据信号置信度调整
        confidence_adjustment = signal_info["confidence"]
        final_fraction = conservative_kelly * confidence_adjustment
        
        # 确保在合理范围内
        final_fraction = max(0.02, min(final_fraction, 0.15))  # 2%-15%
        
        # 计算仓位价值
        position_value = available_cash * final_fraction
        
        # 不能超过单只股票最大仓位
        position_value = min(position_value, max_position_value)
        
        # 计算股数
        shares = int(position_value / price)
        
        # 确保有足够现金
        trade_value = shares * price
        commission = trade_value * self.config["trading"]["commission"]
        total_cost = trade_value + commission
        
        if total_cost > available_cash:
            shares = int((available_cash * 0.95) / price)  # 留5%缓冲
        
        return max(0, shares)
    
    def check_risk_limits(self, symbol, price, shares, signal):
        """
        检查风险限制
        
        Args:
            symbol: 股票代码
            price: 价格
            shares: 股数
            signal: 交易信号
            
        Returns:
            bool: 是否通过风险检查
        """
        # 计算交易价值
        trade_value = shares * price
        
        # 1. 检查单只股票仓位限制
        if trade_value > self.initial_capital * self.config["trading"]["max_position_size"]:
            print(f"   ⚠️ {symbol}: 超过单只股票最大仓位限制")
            return False
        
        # 2. 检查总仓位限制
        current_positions_value = sum(
            pos["shares"] * price  # 使用当前价格估算
            for pos in self.portfolio["positions"].values()
        )
        
        total_exposure = current_positions_value + (trade_value if signal == "BUY" else 0)
        if total_exposure > self.initial_capital * self.config["trading"]["max_portfolio_exposure"]:
            print(f"   ⚠️ {symbol}: 超过总仓位限制")
            return False
        
        # 3. 检查波动率限制
        # 在高波动率环境下减少仓位
        # 这部分可以在calculate_position_size中实现
        
        return True
    
    def execute_trade(self, symbol, signal, shares, price, signal_info):
        """
        执行交易
        
        Args:
            symbol: 股票代码
            signal: 交易信号
            shares: 股数
            price: 价格
            signal_info: 信号信息
            
        Returns:
            bool: 交易是否成功
        """
        if shares == 0:
            return False
        
        # 检查风险限制
        if not self.check_risk_limits(symbol, price, shares, signal):
            return False
        
        trade_value = shares * price
        commission = trade_value * self.config["trading"]["commission"]
        total_cost = trade_value + commission
        
        if signal == "BUY":
            if total_cost > self.portfolio["cash"]:
                print(f"   ❌ {symbol}: 现金不足，无法购买 {shares}股")
                return False
            
            # 更新投资组合
            self.portfolio["cash"] -= total_cost
            
            if symbol in self.portfolio["positions"]:
                # 更新现有仓位
                pos = self.portfolio["positions"][symbol]
                total_shares = pos["shares"] + shares
                total_cost_basis = (pos["shares"] * pos["avg_price"]) + trade_value
                new_avg_price = total_cost_basis / total_shares
                
                self.portfolio["positions"][symbol] = {
                    "shares": total_shares,
                    "avg_price": new_avg_price,
                    "entry_date": pos["entry_date"],
                    "stop_loss": price * (1 - self.config["trading"]["stop_loss"]),
                    "take_profit": price * (1 + self.config["trading"]["take_profit"]),
                    "trailing_stop": price * (1 - self.config["trading"]["trailing_stop"]),
                    "signal_info": signal_info
                }
            else:
                # 新建仓位
                self.portfolio["positions"][symbol] = {
                    "shares": shares,
                    "avg_price": price,
                    "entry_date": datetime.now().strftime("%Y-%m-%d"),
                    "stop_loss": price * (1 - self.config["trading"]["stop_loss"]),
                    "take_profit": price * (1 + self.config["trading"]["take_profit"]),
                    "trailing_stop": price * (1 - self.config["trading"]["trailing_stop"]),
                    "signal_info": signal_info
                }
            
            print(f"   ✅ {symbol}: 买入 {shares}股 @ ${price:.2f} (仓位: ${trade_value:.2f}, 置信度: {signal_info['confidence']:.2%})")
            
            # 记录交易
            self.trades.append({
                "date": datetime.now().strftime("%Y-%m-%d"),
                "symbol": symbol,
                "action": "BUY",
                "shares": shares,
                "price": price,
                "value": trade_value,
                "confidence": signal_info["confidence"],
                "details": signal_info["details"]
            })
            
        elif signal == "SELL":
            if symbol not in self.portfolio["positions"]:
                print(f"   ❌ {symbol}: 没有该股票的持仓")
                return False
            
            pos = self.portfolio["positions"][symbol]
            if shares > pos["shares"]:
                shares = pos["shares"]  # 卖出全部持仓
            
            # 计算盈亏
            cost_basis = shares * pos["avg_price"]
            sale_value = shares * price
            commission = sale_value * self.config["trading"]["commission"]
            net_proceeds = sale_value - commission
            profit = net_proceeds - cost_basis
            profit_pct = (profit / cost_basis) * 100 if cost_basis > 0 else 0
            
            # 更新投资组合
            self.portfolio["cash"] += net_proceeds
            
            # 更新或移除仓位
            if shares == pos["shares"]:
                del self.portfolio["positions"][symbol]
            else:
                self.portfolio["positions"][symbol]["shares"] -= shares
            
            print(f"   ✅ {symbol}: 卖出 {shares}股 @ ${price:.2f} (盈亏: ${profit:.2f}, {profit_pct:.1f}%)")
            
            # 记录交易
            self.trades.append({
                "date": datetime.now().strftime("%Y-%m-%d"),
                "symbol": symbol,
                "action": "SELL",
                "shares": shares,
                "price": price,
                "value": sale_value,
                "profit": profit,
                "profit_pct": profit_pct,
                "confidence": signal_info["confidence"] if "confidence" in signal_info else 0.0,
                "details": signal_info["details"] if "details" in signal_info else {}
            })
        
        # 更新投资组合总价值
        self.update_portfolio_value(price if symbol in self.portfolio["positions"] else None)
        
        return True
    
    def update_portfolio_value(self, current_price=None):
        """
        更新投资组合总价值
        
        Args:
            current_price: 当前价格（用于更新特定股票）
        """
        # 计算持仓价值
        positions_value = 0
        for symbol, pos in self.portfolio["positions"].items():
            # 如果有当前价格，使用当前价格，否则使用平均成本
            if current_price is not None and symbol in self.portfolio["positions"]:
                price = current_price
            else:
                # 这里应该获取实时价格，简化使用平均成本
                price = pos["avg_price"]
            
            positions_value += pos["shares"] * price
        
        # 更新总价值
        self.portfolio["total_value"] = self.portfolio["cash"] + positions_value
        
        # 记录历史
        self.portfolio["history"].append({
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "cash": self.portfolio["cash"],
            "positions_value": positions_value,
            "total_value": self.portfolio["total_value"]
        })
    
    def check_stop_loss_take_profit(self, symbol, current_price):
        """
        检查止损止盈条件
        
        Args:
            symbol: 股票代码
            current_price: 当前价格
            
        Returns:
            str or None: 触发信号 (STOP_LOSS, TAKE_PROFIT, TRAILING_STOP) 或 None
        """
        if symbol not in self.portfolio["positions"]:
            return None
        
        pos = self.portfolio["positions"][symbol]
        
        # 检查止损
        if current_price <= pos["stop_loss"]:
            return "STOP_LOSS"
        
        # 检查止盈
        if current_price >= pos["take_profit"]:
            return "TAKE_PROFIT"
        
        # 检查移动止损
        if current_price <= pos["trailing_stop"]:
            return "TRAILING_STOP"
        
        # 更新移动止损（向上移动）
        if current_price > pos["trailing_stop"] / (1 - self.config["trading"]["trailing_stop"]):
            new_trailing_stop = current_price * (1 - self.config["trading"]["trailing_stop"])
            if new_trailing_stop > pos["trailing_stop"]:
                self.portfolio["positions"][symbol]["trailing_stop"] = new_trailing_stop
        
        return None
    
    def run_backtest(self, symbols, start_date="2024-01-01", end_date="2024-12-31"):
        """
        运行回测
        
        Args:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            dict: 回测结果
        """
        print("=" * 60)
        print("标普500量化交易系统 - 优化版回测")
        print("=" * 60)
        print(f"回测期间: {start_date} 至 {end_date}")
        print(f"初始资金: ${self.initial_capital:,.2f}")
        print(f"目标最大回撤: {self.config['risk']['max_drawdown_target']*100:.1f}%")
        print("-" * 60)
        
        # 重置投资组合
        self.portfolio = {
            "cash": self.initial_capital,
            "positions": {},
            "total_value": self.initial_capital,
            "history": []
        }
        self.trades = []
        
        # 模拟每日交易
        current_date = pd.to_datetime(start_date)
        end_date_dt = pd.to_datetime(end_date)
        
        portfolio_values = []
        dates = []
        
        while current_date <= end_date_dt:
            date_str = current_date.strftime("%Y-%m-%d")
            
            # 跳过周末
            if current_date.weekday() >= 5:
                current_date += timedelta(days=1)
                continue
            
            daily_trades = 0
            
            for symbol in symbols:
                # 获取数据
                df = self.fetch_stock_data(symbol, period="3mo")  # 获取3个月数据
                if df is None or len(df) < 50:
                    continue
                
                # 计算技术指标
                df = self.calculate_technical_indicators(df)
                
                # 生成信号
                signal_info = self.generate_signals(df)
                
                # 获取当前价格
                current_price = df.iloc[-1]['Close']
                
                # 检查止损止盈
                stop_signal = self.check_stop_loss_take_profit(symbol, current_price)
                if stop_signal:
                    print(f"{date_str} {symbol}: 触发{stop_signal}")
                    # 卖出全部持仓
                    if symbol in self.portfolio["positions"]:
                        pos = self.portfolio["positions"][symbol]
                        self.execute_trade(symbol, "SELL", pos["shares"], current_price, {
                            "signal": "SELL",
                            "confidence": 1.0,
                            "details": {"stop_reason": stop_signal}
                        })
                    continue
                
                # 执行交易
                if signal_info["signal"] != "HOLD" and daily_trades < self.config["trading"]["max_daily_trades"]:
                    # 计算仓位
                    shares = self.calculate_position_size(symbol, current_price, signal_info)
                    
                    if shares > 0:
                        success = self.execute_trade(symbol, signal_info["signal"], shares, current_price, signal_info)
                        if success:
                            daily_trades += 1
            
            # 记录每日投资组合价值
            self.update_portfolio_value()
            portfolio_values.append(self.portfolio["total_value"])
            dates.append(date_str)
            
            # 移动到下一天
            current_date += timedelta(days=1)
        
        # 计算性能指标
        results = self.calculate_performance_metrics(portfolio_values, dates)
        
        return results
    
    def calculate_performance_metrics(self, portfolio_values, dates):
        """
        计算性能指标
        
        Args:
            portfolio_values: 投资组合价值列表
            dates: 日期列表
            
        Returns:
            dict: 性能指标
        """
        if len(portfolio_values) == 0:
            return {}
        
        # 转换为numpy数组
        values = np.array(portfolio_values)
        
        # 计算收益率
        returns = np.diff(values) / values[:-1]
        
        # 基本指标
        initial_value = values[0]
        final_value = values[-1]
        total_return = (final_value - initial_value) / initial_value
        
        # 年化收益率
        days = len(values)
        annual_return = (1 + total_return) ** (252 / days) - 1 if days > 0 else 0
        
        # 计算最大回撤
        peak = values[0]
        max_drawdown = 0
        drawdown_duration = 0
        current_drawdown_duration = 0
        
        for i, value in enumerate(values):
            if value > peak:
                peak = value
                current_drawdown_duration = 0
            else:
                drawdown = (peak - value) / peak
                if drawdown > max_drawdown:
                    max_drawdown = drawdown
                
                current_drawdown_duration += 1
                if current_drawdown_duration > drawdown_duration:
                    drawdown_duration = current_drawdown_duration
        
        # 计算夏普比率
        if len(returns) > 0:
            excess_returns = returns - 0.02/252  # 假设无风险利率2%
            sharpe_ratio = np.sqrt(252) * np.mean(excess_returns) / np.std(excess_returns) if np.std(excess_returns) > 0 else 0
        else:
            sharpe_ratio = 0
        
        # 交易统计
        total_trades = len(self.trades)
        winning_trades = [t for t in self.trades if t.get("profit", 0) > 0]
        losing_trades = [t for t in self.trades if t.get("profit", 0) < 0]
        
        win_rate = len(winning_trades) / total_trades if total_trades > 0 else 0
        
        avg_win = np.mean([t["profit"] for t in winning_trades]) if winning_trades else 0
        avg_loss = np.mean([t["profit"] for t in losing_trades]) if losing_trades else 0
        
        profit_loss_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else 0
        
        # 收集结果
        results = {
            "initial_capital": initial_value,
            "final_value": final_value,
            "total_return": total_return,
            "annual_return": annual_return,
            "max_drawdown": max_drawdown,
            "drawdown_duration": drawdown_duration,
            "sharpe_ratio": sharpe_ratio,
            "total_trades": total_trades,
            "winning_trades": len(winning_trades),
            "losing_trades": len(losing_trades),
            "win_rate": win_rate,
            "avg_win": avg_win,
            "avg_loss": avg_loss,
            "profit_loss_ratio": profit_loss_ratio,
            "portfolio_values": values.tolist(),
            "dates": dates,
            "trades": self.trades
        }
        
        return results
    
    def generate_report(self, results):
        """
        生成回测报告
        
        Args:
            results: 回测结果
            
        Returns:
            str: 报告文本
        """
        report = []
        report.append("=" * 60)
        report.append("标普500量化交易系统 - 优化版回测报告")
        report.append("=" * 60)
        report.append("")
        
        # 投资表现
        report.append("投资表现:")
        report.append("-" * 40)
        report.append(f"初始资金:      ${results['initial_capital']:,.2f}")
        report.append(f"最终价值:      ${results['final_value']:,.2f}")
        report.append(f"总收益率:      {results['total_return']*100:+.2f}%")
        report.append(f"年化收益率:    {results['annual_return']*100:+.2f}%")
        report.append("")
        
        # 交易统计
        report.append("交易统计:")
        report.append("-" * 40)
        report.append(f"总交易次数:    {results['total_trades']}")
        report.append(f"盈利交易:      {results['winning_trades']}")
        report.append(f"亏损交易:      {results['losing_trades']}")
        report.append(f"胜率:         {results['win_rate']*100:.1f}%")
        report.append("")
        
        # 盈利质量
        report.append("盈利质量:")
        report.append("-" * 40)
        report.append(f"平均盈利:      ${results['avg_win']:,.2f}")
        report.append(f"平均亏损:      ${results['avg_loss']:,.2f}")
        report.append(f"盈亏比:        {results['profit_loss_ratio']:.2f}")
        report.append("")
        
        # 风险指标
        report.append("风险指标:")
        report.append("-" * 40)
        report.append(f"最大回撤:      {results['max_drawdown']*100:.2f}%")
        report.append(f"回撤持续时间:  {results['drawdown_duration']}天")
        report.append(f"夏普比率:      {results['sharpe_ratio']:.2f}")
        report.append("")
        
        # 风险管理评估
        report.append("风险管理评估:")
        report.append("-" * 40)
        target_drawdown = self.config["risk"]["max_drawdown_target"]
        actual_drawdown = results["max_drawdown"]
        
        if actual_drawdown <= target_drawdown:
            report.append(f"✅ 最大回撤控制: {actual_drawdown*100:.2f}% ≤ 目标{target_drawdown*100:.1f}%")
        else:
            report.append(f"⚠️ 最大回撤超标: {actual_drawdown*100:.2f}% > 目标{target_drawdown*100:.1f}%")
        
        if results['sharpe_ratio'] > 1.0:
            report.append(f"✅ 夏普比率优秀: {results['sharpe_ratio']:.2f}")
        elif results['sharpe_ratio'] > 0:
            report.append(f"📊 夏普比率可接受: {results['sharpe_ratio']:.2f}")
        else:
            report.append(f"⚠️ 夏普比率需改善: {results['sharpe_ratio']:.2f}")
        
        report.append("")
        
        # 当前持仓
        report.append("当前持仓:")
        report.append("-" * 40)
        if self.portfolio["positions"]:
            for symbol, pos in self.portfolio["positions"].items():
                current_price = pos["avg_price"]  # 简化，实际应获取当前价格
                position_value = pos["shares"] * current_price
                unrealized_pnl = (current_price - pos["avg_price"]) * pos["shares"]
                unrealized_pnl_pct = (current_price / pos["avg_price"] - 1) * 100
                
                report.append(f"{symbol}: {pos['shares']}股 @ ${pos['avg_price']:.2f}")
                report.append(f"    持仓价值: ${position_value:,.2f}")
                report.append(f"    浮动盈亏: ${unrealized_pnl:,.2f} ({unrealized_pnl_pct:+.1f}%)")
        else:
            report.append("无持仓")
        
        report.append(f"现金:         ${self.portfolio['cash']:,.2f}")
        
        report.append("")
        report.append("=" * 60)
        
        return "\n".join(report)


# 主函数
def main():
    """主函数"""
    print("标普500量化交易系统 - 优化版")
    print("专注于控制最大回撤在10%以内")
    print("-" * 50)
    
    # 创建系统实例
    system = SP500QuantSystemOptimized(initial_capital=100000)
    
    # 标普500代表性股票
    sp500_symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA", "JPM", "JNJ", "V", "WMT"]
    
    # 运行回测
    print("开始回测...")
    results = system.run_backtest(
        symbols=sp500_symbols,
        start_date="2024-01-01",
        end_date="2024-12-31"
    )
    
    # 生成报告
    report = system.generate_report(results)
    print(report)
    
    # 保存报告
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_filename = f"sp500_optimized_backtest_report_{timestamp}.txt"
    
    with open(report_filename, "w") as f:
        f.write(report)
    
    print(f"报告已保存到: {report_filename}")
    
    # 输出关键结论
    print("\n" + "=" * 60)
    print("优化总结:")
    print("=" * 60)
    
    target_drawdown = system.config["risk"]["max_drawdown_target"]
    actual_drawdown = results["max_drawdown"]
    
    if actual_drawdown <= target_drawdown:
        print(f"✅ 成功控制最大回撤在{target_drawdown*100:.1f}%以内")
        print(f"   实际回撤: {actual_drawdown*100:.2f}%")
    else:
        print(f"⚠️ 最大回撤略超目标")
        print(f"   目标: {target_drawdown*100:.1f}%, 实际: {actual_drawdown*100:.2f}%")
    
    print(f"📊 年化收益率: {results['annual_return']*100:+.2f}%")
    print(f"📈 夏普比率: {results['sharpe_ratio']:.2f}")
    print(f"🎯 胜率: {results['win_rate']*100:.1f}%")
    print(f"💰 盈亏比: {results['profit_loss_ratio']:.2f}")
    
    # 建议
    print("\n优化建议:")
    if actual_drawdown > target_drawdown:
        print("1. 进一步降低单只股票最大仓位限制")
        print("2. 提高止损比例到10-12%")
        print("3. 增加信号确认条件，减少错误交易")
    else:
        print("1. 当前风险控制参数有效，可保持")
        print("2. 可考虑小幅增加仓位以提升收益")
        print("3. 继续监控回撤，确保稳定在10%以内")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
