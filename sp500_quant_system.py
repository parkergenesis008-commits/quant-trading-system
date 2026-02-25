#!/usr/bin/env python3
"""
标普500量化交易系统
目标：创建一个可以盈利的自动化交易系统
"""

import pandas as pd
import numpy as np
import yfinance as yf
import requests
import json
import os
from datetime import datetime, timedelta
import time
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

class SP500QuantSystem:
    def __init__(self, api_key=None, data_dir="sp500_data"):
        """
        初始化量化交易系统
        
        Args:
            api_key: Alpha Vantage API密钥
            data_dir: 数据存储目录
        """
        self.api_key = api_key or "PLP9CLVFP2P5ZZ28"  # 使用现有API密钥
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # 标普500成分股列表（前50只作为示例）
        self.sp500_symbols = [
            'AAPL', 'MSFT', 'AMZN', 'GOOGL', 'GOOG', 'TSLA', 'NVDA', 'META', 
            'BRK-B', 'UNH', 'JNJ', 'XOM', 'JPM', 'V', 'PG', 'HD', 'MA', 
            'CVX', 'ABBV', 'LLY', 'AVGO', 'PEP', 'COST', 'MRK', 'BAC', 
            'KO', 'PFE', 'TMO', 'WMT', 'DIS', 'CSCO', 'MCD', 'ABT', 'ACN', 
            'DHR', 'NFLX', 'VZ', 'ADBE', 'CMCSA', 'NKE', 'WFC', 'PM', 'LIN', 
            'T', 'UPS', 'ORCL', 'IBM', 'QCOM', 'AMD', 'INTC'
        ]
        
        # 系统配置
        self.config = {
            "trading": {
                "initial_capital": 100000,  # 初始资金 $100,000
                "max_position_size": 0.1,   # 单只股票最大仓位 10%
                "stop_loss": 0.08,          # 止损线 8%
                "take_profit": 0.15,        # 止盈线 15%
                "commission": 0.001,        # 交易佣金 0.1%
            },
            "data": {
                "lookback_days": 365,       # 回看天数
                "update_interval": 3600,    # 数据更新间隔（秒）
            },
            "strategies": {
                "momentum": True,           # 动量策略
                "mean_reversion": True,     # 均值回归策略
                "trend_following": True,    # 趋势跟踪策略
            }
        }
        
        # 系统状态
        self.portfolio = {
            "cash": self.config["trading"]["initial_capital"],
            "positions": {},  # {symbol: {"shares":数量, "avg_price":平均成本}}
            "history": [],    # 交易历史
            "performance": {} # 性能指标
        }
        
        print(f"✅ 标普500量化交易系统初始化完成")
        print(f"   初始资金: ${self.config['trading']['initial_capital']:,}")
        print(f"   监控股票数: {len(self.sp500_symbols)}")
        print(f"   数据目录: {self.data_dir.absolute()}")
    
    def fetch_stock_data(self, symbol, period="1y"):
        """
        获取股票历史数据
        
        Args:
            symbol: 股票代码
            period: 时间周期 (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
        
        Returns:
            pandas DataFrame with historical data
        """
        try:
            # 检查本地缓存
            cache_file = self.data_dir / f"{symbol}_historical.csv"
            if cache_file.exists():
                data = pd.read_csv(cache_file, index_col=0, parse_dates=True)
                # 检查数据是否足够新
                if not data.empty and (datetime.now() - data.index[-1]).days < 1:
                    print(f"   📊 {symbol}: 使用缓存数据 ({len(data)}天)")
                    return data
            
            print(f"   📥 {symbol}: 下载历史数据...")
            stock = yf.Ticker(symbol)
            data = stock.history(period=period)
            
            if not data.empty:
                # 保存到缓存
                data.to_csv(cache_file)
                print(f"   ✅ {symbol}: 下载完成 ({len(data)}天数据)")
            else:
                print(f"   ⚠️ {symbol}: 无数据返回")
            
            return data
            
        except Exception as e:
            print(f"   ❌ {symbol}: 数据获取失败 - {str(e)}")
            return pd.DataFrame()
    
    def calculate_technical_indicators(self, data):
        """
        计算技术指标
        
        Args:
            data: 股票历史数据
            
        Returns:
            DataFrame with technical indicators
        """
        if data.empty:
            return data
        
        df = data.copy()
        
        # 移动平均线
        df['SMA_20'] = df['Close'].rolling(window=20).mean()
        df['SMA_50'] = df['Close'].rolling(window=50).mean()
        df['SMA_200'] = df['Close'].rolling(window=200).mean()
        
        # 指数移动平均线
        df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
        df['EMA_26'] = df['Close'].ewm(span=26, adjust=False).mean()
        
        # MACD
        df['MACD'] = df['EMA_12'] - df['EMA_26']
        df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_Histogram'] = df['MACD'] - df['MACD_Signal']
        
        # 相对强弱指数 (RSI)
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
        
        # 波动率
        df['Volatility'] = df['Close'].pct_change().rolling(window=20).std() * np.sqrt(252)
        
        # 成交量指标
        df['Volume_SMA'] = df['Volume'].rolling(window=20).mean()
        df['Volume_Ratio'] = df['Volume'] / df['Volume_SMA']
        
        return df
    
    def generate_signals(self, symbol, data):
        """
        生成交易信号
        
        Args:
            symbol: 股票代码
            data: 包含技术指标的数据
            
        Returns:
            dict with trading signals
        """
        if data.empty or len(data) < 50:
            return {"symbol": symbol, "signal": "HOLD", "confidence": 0}
        
        latest = data.iloc[-1]
        
        signals = {
            "symbol": symbol,
            "price": latest['Close'],
            "signals": {},
            "overall_signal": "HOLD",
            "confidence": 0
        }
        
        # 1. 动量策略信号
        if self.config["strategies"]["momentum"]:
            momentum_score = 0
            
            # RSI动量
            if latest['RSI'] < 30:
                momentum_score += 2  # 超卖，买入信号
            elif latest['RSI'] > 70:
                momentum_score -= 2  # 超买，卖出信号
            
            # MACD动量
            if latest['MACD'] > latest['MACD_Signal'] and latest['MACD_Histogram'] > 0:
                momentum_score += 1
            elif latest['MACD'] < latest['MACD_Signal'] and latest['MACD_Histogram'] < 0:
                momentum_score -= 1
            
            signals["signals"]["momentum"] = {
                "score": momentum_score,
                "signal": "BUY" if momentum_score > 0 else "SELL" if momentum_score < 0 else "HOLD"
            }
        
        # 2. 均值回归策略信号
        if self.config["strategies"]["mean_reversion"]:
            mean_reversion_score = 0
            
            # 布林带回归
            if latest['Close'] < latest['BB_Lower']:
                mean_reversion_score += 2  # 价格低于下轨，买入信号
            elif latest['Close'] > latest['BB_Upper']:
                mean_reversion_score -= 2  # 价格高于上轨，卖出信号
            
            # 移动平均回归
            if latest['Close'] < latest['SMA_20'] * 0.95:
                mean_reversion_score += 1
            elif latest['Close'] > latest['SMA_20'] * 1.05:
                mean_reversion_score -= 1
            
            signals["signals"]["mean_reversion"] = {
                "score": mean_reversion_score,
                "signal": "BUY" if mean_reversion_score > 0 else "SELL" if mean_reversion_score < 0 else "HOLD"
            }
        
        # 3. 趋势跟踪策略信号
        if self.config["strategies"]["trend_following"]:
            trend_score = 0
            
            # 移动平均线趋势
            if latest['SMA_20'] > latest['SMA_50'] > latest['SMA_200']:
                trend_score += 2  # 多头排列，买入信号
            elif latest['SMA_20'] < latest['SMA_50'] < latest['SMA_200']:
                trend_score -= 2  # 空头排列，卖出信号
            
            # 价格在均线上方
            if latest['Close'] > latest['SMA_50']:
                trend_score += 1
            elif latest['Close'] < latest['SMA_50']:
                trend_score -= 1
            
            signals["signals"]["trend_following"] = {
                "score": trend_score,
                "signal": "BUY" if trend_score > 0 else "SELL" if trend_score < 0 else "HOLD"
            }
        
        # 综合信号
        total_score = 0
        for strategy, info in signals["signals"].items():
            total_score += info["score"]
        
        # 确定最终信号
        if total_score >= 2:
            signals["overall_signal"] = "BUY"
            signals["confidence"] = min(total_score / 6, 1.0)  # 归一化到0-1
        elif total_score <= -2:
            signals["overall_signal"] = "SELL"
            signals["confidence"] = min(abs(total_score) / 6, 1.0)
        else:
            signals["overall_signal"] = "HOLD"
            signals["confidence"] = 0
        
        return signals
    
    def calculate_position_size(self, symbol, price, signal_confidence):
        """
        计算仓位大小
        
        Args:
            symbol: 股票代码
            price: 当前价格
            signal_confidence: 信号置信度
            
        Returns:
            建议购买的股数
        """
        max_position_value = self.config["trading"]["initial_capital"] * self.config["trading"]["max_position_size"]
        
        # 根据置信度调整仓位
        position_value = max_position_value * signal_confidence
        
        # 考虑现有仓位
        if symbol in self.portfolio["positions"]:
            current_position = self.portfolio["positions"][symbol]
            current_value = current_position["shares"] * price
            position_value = max(0, position_value - current_value)
        
        # 确保有足够现金
        available_cash = self.portfolio["cash"]
        position_value = min(position_value, available_cash * 0.9)  # 保留10%现金
        
        # 计算股数
        shares = int(position_value / price)
        
        return shares
    
    def execute_trade(self, symbol, signal, shares, price):
        """
        执行交易
        
        Args:
            symbol: 股票代码
            signal: 交易信号 (BUY/SELL)
            shares: 股数
            price: 交易价格
            
        Returns:
            bool: 交易是否成功
        """
        if shares == 0:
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
                    "entry_date": pos["entry_date"]
                }
            else:
                # 新建仓位
                self.portfolio["positions"][symbol] = {
                    "shares": shares,
                    "avg_price": price,
                    "entry_date": datetime.now().strftime("%Y-%m-%d")
                }
            
            print(f"   ✅ {symbol}: 买入 {shares}股 @ ${price:.2f} (总成本: ${total_cost:.2f})")
            
        elif signal == "SELL":
            if symbol not in self.portfolio["positions"]:
                print(f"   ❌ {symbol}: 无持仓，无法卖出")
                return False
            
            pos = self.portfolio["positions"][symbol]
            if shares > pos["shares"]:
                print(f"   ❌ {symbol}: 持仓不足，无法卖出 {shares}股")
                return False
            
            # 更新投资组合
            self.portfolio["cash"] += trade_value - commission
            
            if shares == pos["shares"]:
                # 清仓
                del self.portfolio["positions"][symbol]
            else:
                # 部分卖出
                self.portfolio["positions"][symbol]["shares"] -= shares
            
            # 计算盈亏
            cost_basis = shares * pos["avg_price"]
            profit = trade_value - cost_basis - commission
            profit_pct = (profit / cost_basis) * 100 if cost_basis > 0 else 0
            
            print(f"   ✅ {symbol}: 卖出 {shares}股 @ ${price:.2f} (盈利: ${profit:.2f}, {profit_pct:.1f}%)")
        
        # 记录交易历史
        trade_record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "symbol": symbol,
            "action": signal,
            "shares": shares,
            "price": price,
            "commission": commission,
            "total": total_cost if signal == "BUY" else trade_value - commission
        }
        self.portfolio["history"].append(trade_record)
        
        return True
    
    def run_backtest(self, start_date="2024-01-01", end_date="2025-01-01"):
        """
        运行回测
        
        Args:
            start_date: 回测开始日期
            end_date: 回测结束日期
            
        Returns:
            dict with backtest results
        """
        print(f"\n🔍 开始回测: {start_date} 到 {end_date}")
        
        # 重置投资组合
        self.portfolio = {
            "cash": self.config["trading"]["initial_capital"],
            "positions": {},
            "history": [],
            "performance": {}
        }
        
        # 获取回测期间的数据
        backtest_results = []
        
        # 简化回测：每月第一天交易
        dates = pd.date_range(start=start_date, end=end_date, freq='MS')
        
        for i, date in enumerate(dates):
            if i >= len(dates) - 1:
                continue
            
            period_start = date.strftime("%Y-%m-%d")
            period_end = dates[i+1].strftime("%Y-%m-%d")
            
            print(f"\n📅 回测周期: {period_start} 到 {period_end}")
            
            # 为每只股票生成信号
            for symbol in self.sp500_symbols[:10]:  # 只测试前10只以加快速度
                try:
                    # 获取股票数据
                    stock_data = self.fetch_stock_data(symbol, period="1mo")
                    if stock_data is None or len(stock_data) < 20:
                        continue
                    
                    # 计算技术指标
                    indicators = self.calculate_technical_indicators(stock_data)
                    
                    # 生成交易信号
                    signals = self.generate_signals(symbol, indicators)
                    
                    # 获取当前信号
                    current_signal = signals.get('overall_signal', 'HOLD')
                    
                    # 执行交易
                    if current_signal == 'BUY':
                        # 计算买入数量
                        price = stock_data['Close'].iloc[-1]
                        max_investment = self.portfolio['cash'] * self.config['trading']['max_position_size']
                        shares = int(max_investment / price)
                        
                        if shares > 0 and price > 0:
                            cost = shares * price * (1 + self.config['trading']['commission'])
                            if cost <= self.portfolio['cash']:
                                # 执行买入
                                self.portfolio['cash'] -= cost
                                if symbol in self.portfolio['positions']:
                                    self.portfolio['positions'][symbol]['shares'] += shares
                                    self.portfolio['positions'][symbol]['cost'] += cost
                                else:
                                    self.portfolio['positions'][symbol] = {
                                        'shares': shares,
                                        'cost': cost,
                                        'entry_price': price,
                                        'entry_date': period_start
                                    }
                                
                                print(f"  📈 买入 {symbol}: {shares}股 @ ${price:.2f}")
                    
                    elif current_signal == 'SELL' and symbol in self.portfolio['positions']:
                        # 执行卖出
                        position = self.portfolio['positions'][symbol]
                        price = stock_data['Close'].iloc[-1]
                        proceeds = position['shares'] * price * (1 - self.config['trading']['commission'])
                        
                        self.portfolio['cash'] += proceeds
                        profit = proceeds - position['cost']
                        profit_pct = (profit / position['cost']) * 100
                        
                        print(f"  📉 卖出 {symbol}: {position['shares']}股 @ ${price:.2f} | 盈利: ${profit:.2f} ({profit_pct:.1f}%)")
                        
                        # 记录交易历史
                        self.portfolio['history'].append({
                            'date': period_start,
                            'symbol': symbol,
                            'action': 'SELL',
                            'shares': position['shares'],
                            'price': price,
                            'profit': profit,
                            'profit_pct': profit_pct
                        })
                        
                        # 移除持仓
                        del self.portfolio['positions'][symbol]
                    
                    # 检查止损止盈
                    if symbol in self.portfolio['positions']:
                        position = self.portfolio['positions'][symbol]
                        current_price = stock_data['Close'].iloc[-1]
                        profit_pct = ((current_price - position['entry_price']) / position['entry_price']) * 100
                        
                        # 检查止损
                        if profit_pct <= -self.config['trading']['stop_loss'] * 100:
                            proceeds = position['shares'] * current_price * (1 - self.config['trading']['commission'])
                            self.portfolio['cash'] += proceeds
                            loss = proceeds - position['cost']
                            
                            print(f"  ⚠️  止损 {symbol}: 亏损 {profit_pct:.1f}% | 损失: ${loss:.2f}")
                            
                            self.portfolio['history'].append({
                                'date': period_start,
                                'symbol': symbol,
                                'action': 'STOP_LOSS',
                                'shares': position['shares'],
                                'price': current_price,
                                'profit': loss,
                                'profit_pct': profit_pct
                            })
                            
                            del self.portfolio['positions'][symbol]
                        
                        # 检查止盈
                        elif profit_pct >= self.config['trading']['take_profit'] * 100:
                            proceeds = position['shares'] * current_price * (1 - self.config['trading']['commission'])
                            self.portfolio['cash'] += proceeds
                            profit = proceeds - position['cost']
                            
                            print(f"  ✅ 止盈 {symbol}: 盈利 {profit_pct:.1f}% | 收益: ${profit:.2f}")
                            
                            self.portfolio['history'].append({
                                'date': period_start,
                                'symbol': symbol,
                                'action': 'TAKE_PROFIT',
                                'shares': position['shares'],
                                'price': current_price,
                                'profit': profit,
                                'profit_pct': profit_pct
                            })
                            
                            del self.portfolio['positions'][symbol]
                
                except Exception as e:
                    print(f"  ❌ 处理{symbol}时出错: {str(e)}")
                    continue
            
            # 计算周期末投资组合价值
            portfolio_value = self.portfolio['cash']
            for symbol, position in self.portfolio['positions'].items():
                try:
                    # 获取当前价格
                    stock_data = self.get_stock_data(symbol, period_end, period_end)
                    if stock_data is not None and len(stock_data) > 0:
                        current_price = stock_data['Close'].iloc[-1]
                        portfolio_value += position['shares'] * current_price
                except:
                    continue
            
            # 记录回测结果
            backtest_results.append({
                'date': period_end,
                'cash': self.portfolio['cash'],
                'positions': len(self.portfolio['positions']),
                'portfolio_value': portfolio_value,
                'total_trades': len(self.portfolio['history'])
            })
        
        # 计算最终性能指标
        initial_capital = self.config['trading']['initial_capital']
        final_value = backtest_results[-1]['portfolio_value'] if backtest_results else initial_capital
        
        total_return = ((final_value - initial_capital) / initial_capital) * 100
        annual_return = total_return / (len(dates) / 12) if len(dates) > 0 else 0
        
        # 计算胜率
        winning_trades = [t for t in self.portfolio['history'] if t.get('profit', 0) > 0]
        losing_trades = [t for t in self.portfolio['history'] if t.get('profit', 0) <= 0]
        win_rate = len(winning_trades) / len(self.portfolio['history']) * 100 if self.portfolio['history'] else 0
        
        # 计算平均盈利/亏损
        avg_win = np.mean([t['profit'] for t in winning_trades]) if winning_trades else 0
        avg_loss = np.mean([t['profit'] for t in losing_trades]) if losing_trades else 0
        profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else 0
        
        # 保存性能指标
        self.portfolio['performance'] = {
            'initial_capital': initial_capital,
            'final_value': final_value,
            'total_return_pct': total_return,
            'annual_return_pct': annual_return,
            'total_trades': len(self.portfolio['history']),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate_pct': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'max_drawdown': self.calculate_max_drawdown(backtest_results),
            'sharpe_ratio': self.calculate_sharpe_ratio(backtest_results)
        }
        
        return {
            'results': backtest_results,
            'history': self.portfolio['history'],
            'performance': self.portfolio['performance']
        }
    
    def calculate_max_drawdown(self, backtest_results):
        """计算最大回撤"""
        if not backtest_results:
            return 0
        
        values = [r['portfolio_value'] for r in backtest_results]
        peak = values[0]
        max_dd = 0
        
        for value in values:
            if value > peak:
                peak = value
            dd = (peak - value) / peak * 100
            if dd > max_dd:
                max_dd = dd
        
        return max_dd
    
    def calculate_sharpe_ratio(self, backtest_results, risk_free_rate=0.02):
        """计算夏普比率"""
        if len(backtest_results) < 2:
            return 0
        
        values = [r['portfolio_value'] for r in backtest_results]
        returns = []
        
        for i in range(1, len(values)):
            if values[i-1] > 0:
                returns.append((values[i] - values[i-1]) / values[i-1])
        
        if not returns:
            return 0
        
        avg_return = np.mean(returns)
        std_return = np.std(returns)
        
        if std_return == 0:
            return 0
        
        # 年化夏普比率
        sharpe = (avg_return - risk_free_rate/252) / std_return * np.sqrt(252)
        return sharpe
    
    def generate_report(self, backtest_results):
        """生成回测报告"""
        if not backtest_results:
            return "无回测数据"
        
        performance = self.portfolio['performance']
        
        report = f"""
        ============================================
        标普500量化交易系统 - 回测报告
        ============================================
        
        投资表现:
        --------------------------------------------
        初始资金:      ${performance['initial_capital']:,.2f}
        最终价值:      ${performance['final_value']:,.2f}
        总收益率:      {performance['total_return_pct']:.2f}%
        年化收益率:    {performance['annual_return_pct']:.2f}%
        
        交易统计:
        --------------------------------------------
        总交易次数:    {performance['total_trades']}
        盈利交易:      {performance['winning_trades']}
        亏损交易:      {performance['losing_trades']}
        胜率:         {performance['win_rate_pct']:.1f}%
        
        盈利质量:
        --------------------------------------------
        平均盈利:      ${performance['avg_win']:,.2f}
        平均亏损:      ${performance['avg_loss']:,.2f}
        盈亏比:       {performance['profit_factor']:.2f}
        
        风险指标:
        --------------------------------------------
        最大回撤:      {performance['max_drawdown']:.2f}%
        夏普比率:      {performance['sharpe_ratio']:.2f}
        
        当前持仓:
        --------------------------------------------
        现金:         ${self.portfolio['cash']:,.2f}
        持仓数量:     {len(self.portfolio['positions'])}
        """
        
        # 添加持仓详情
        if self.portfolio['positions']:
            report += "\n        持仓详情:\n        --------------------------------------------\n"
            for symbol, position in self.portfolio['positions'].items():
                report += f"        {symbol}: {position['shares']}股\n"
        
        # 添加最近交易
        if self.portfolio['history'][-5:]:
            report += "\n        最近5笔交易:\n        --------------------------------------------\n"
            for trade in self.portfolio['history'][-5:]:
                action_icon = "📈" if trade['action'] == 'BUY' else "📉" if trade['action'] == 'SELL' else "⚠️"
                profit_color = "🟢" if trade['profit'] > 0 else "🔴"
                report += f"        {action_icon} {trade['date']} {trade['symbol']} {trade['action']}: "
                report += f"{trade['shares']}股 @ ${trade['price']:.2f} | "
                report += f"{profit_color} ${trade['profit']:.2f} ({trade['profit_pct']:.1f}%)\n"
        
        report += "\n        ============================================\n"
        
        return report
    
    def run_live_monitoring(self, interval_hours=24):
        """运行实时监控"""
        print(f"\n🚀 启动实时监控 (每{interval_hours}小时运行一次)")
        
        while True:
            try:
                print(f"\n⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - 开始监控周期")
                
                # 获取最新数据
                for symbol in self.sp500_symbols[:20]:  # 监控前20只股票
                    try:
                        # 获取最近30天数据
                        end_date = datetime.now().strftime("%Y-%m-%d")
                        start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
                        
                        stock_data = self.get_stock_data(symbol, start_date, end_date)
                        if stock_data is None or len(stock_data) < 20:
                            continue
                        
                        # 计算指标和信号
                        indicators = self.calculate_indicators(stock_data)
                        signals = self.generate_signals(indicators)
                        
                        current_signal = signals.iloc[-1] if len(signals) > 0 else {}
                        
                        if current_signal.get('signal') == 'BUY':
                            print(f"  🔔 {symbol}: 买入信号 | 价格: ${stock_data['Close'].iloc[-1]:.2f}")
                        elif current_signal.get('signal') == 'SELL':
                            print(f"  🔔 {symbol}: 卖出信号 | 价格: ${stock_data['Close'].iloc[-1]:.2f}")
                    
                    except Exception as e:
                        print(f"  ❌ 监控{symbol}时出错: {str(e)}")
                        continue
                
                print(f"⏰ 监控完成，等待{interval_hours}小时...")
                time.sleep(interval_hours * 3600)
            
            except KeyboardInterrupt:
                print("\n🛑 用户中断监控")
                break
            except Exception as e:
                print(f"❌ 监控循环出错: {str(e)}")
                time.sleep(300)  # 出错后等待5分钟

def main():
    """主函数"""
    print("🚀 启动标普500量化交易系统")
    
    # 创建系统实例
    system = SP500QuantSystem()
    
    # 测试数据获取
    print("\n📊 测试数据获取...")
    test_data = system.get_stock_data('AAPL', '2025-01-01', '2025-12-31')
    if test_data is not None:
        print(f"✅ 成功获取AAPL数据: {len(test_data)}天")
        print(f"   最新价格: ${test_data['Close'].iloc[-1]:.2f}")
    else:
        print("❌ 数据获取失败")
        return
    
    # 运行回测
    print("\n🔍 运行回测 (2024年)...")
    backtest_results = system.run_backtest('2024-01-01', '2024-12-31')
    
    # 生成报告
    report = system.generate_report(backtest_results['results'])
    print(report)
    
    # 保存报告
    report_file = system.data_dir / f"backtest_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"📄 报告已保存: {report_file}")
    
    # 询问是否启动实时监控
    print("\n❓ 是否启动实时监控? (y/n)")
    choice = input().strip().lower()
    
    if choice == 'y':
        system.run_live_monitoring(interval_hours=24)
    else:
        print("👋 系统退出")

if __name__ == "__main__":
    main()